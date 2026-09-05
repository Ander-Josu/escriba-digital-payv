"""Streamlit interface for the PAyV digital scribe."""

import json
import os
import sys
from pathlib import Path

import streamlit as st
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audio_io import guardar_audio_grabado, guardar_transcripcion
from src.config import (
    BASE_DIR,
    CARPETA_AUDIOS,
    CARPETA_DEMO_JSON,
    CARPETA_INFORMES_DOCX,
    CARPETA_INFORMES_PDF,
    CARPETA_PAYV_JSON,
    CARPETA_TRANSCRIPCIONES,
    MODELO_OLLAMA,
    MODELO_WHISPER,
    PLANTILLA_PDF,
    RUTA_CASOS_DEMO,
    URL_OLLAMA,
    asegurar_directorios,
    configurar_ffmpeg_local,
    verificar_ffmpeg,
    verificar_ollama,
)
from src.demo import cargar_casos_demo, cargar_json_demo
from src.docx_writer import generar_docx_payv
from src.evidence import (
    campos_con_evidencia,
    crear_registro_trazabilidad,
    etiquetas_campos_evidencia,
    extraer_evidencias,
)
from src.payv_generation import (
    estructurar_con_ollama,
    estructurar_con_openai,
    guardar_informe_json,
)
from src.payv_schema import CAMPOS_PAYV, ETIQUETAS_CAMPOS, normalizar_informe_payv
from src.pdf_writer import preparar_datos_pdf, mostrar_campos_pdf, rellenar_pdf_editable
from src.quality import evaluar_calidad_payv, etiquetas_campos
from src.transcript_correction import (
    corregir_transcripcion_ollama,
    corregir_transcripcion_openai,
    guardar_transcripcion_corregida,
)
from src.transcription import (
    cargar_modelo_whisper as cargar_modelo_whisper_sin_cache,
    transcribir_audio_con_whisper,
)
from src.ui import aplicar_estilos, render_cabecera, render_paso, render_sidebar_estado


st.set_page_config(
    page_title="Escriba digital PAyV",
    page_icon="📝",
    layout="wide",
)

aplicar_estilos()
asegurar_directorios()
try:
    configurar_ffmpeg_local()
except Exception:
    st.warning("No se ha podido preparar ffmpeg. El modo demo sigue disponible; para transcribir instala ffmpeg o reinstala imageio-ffmpeg.")


@st.cache_resource
def cargar_modelo_whisper(nombre_modelo: str = "base"):
    """Load Whisper once and keep it cached while Streamlit is running."""
    return cargar_modelo_whisper_sin_cache(nombre_modelo)


def reiniciar_flujo() -> None:
    """Clear session state values from the current interview flow."""
    claves = [
        "ruta_audio",
        "ruta_transcripcion",
        "ruta_transcripcion_corregida",
        "texto_transcrito",
        "informe_payv",
        "informe_payv_revisado",
        "evidencias_payv",
        "ruta_docx_generado",
        "ruta_pdf_generado",
        "procesado_ok",
        "modo_estructuracion",
        "caso_demo",
    ]

    for clave in claves:
        st.session_state.pop(clave, None)


def obtener_widget_audio():
    """Show Streamlit's audio recorder, with compatibility fallback."""
    if hasattr(st, "audio_input"):
        return st.audio_input(
            "Pulsa para grabar la entrevista PAyV",
            key="grabacion_payv",
        )

    return st.experimental_audio_input(
        "Pulsa para grabar la entrevista PAyV",
        key="grabacion_payv",
    )


def mostrar_error_validacion_payv(error: ValidationError) -> None:
    """Render a readable schema validation error for the user."""
    st.error("La IA devolvió una estructura que no cumple el esquema PAyV.")
    with st.expander("Detalle técnico de validación"):
        st.json(error.errors())


@st.cache_data
def cargar_casos_demo_cache():
    """Load synthetic presentation cases."""
    return cargar_casos_demo(RUTA_CASOS_DEMO, CARPETA_DEMO_JSON)


def cargar_demo_en_sesion(caso, incluir_json: bool) -> None:
    """Load a demo transcript and optionally a generated JSON into session state."""
    reiniciar_flujo()
    st.session_state["texto_transcrito"] = caso.transcripcion_referencia
    st.session_state["caso_demo"] = caso.case_id
    st.session_state["modo_estructuracion"] = "Demo sintético"

    if incluir_json and caso.json_demo_path:
        informe_demo = cargar_json_demo(caso.json_demo_path)
        st.session_state["informe_payv"] = normalizar_informe_payv(informe_demo)
        st.session_state["evidencias_payv"] = extraer_evidencias(informe_demo)
        st.session_state["procesado_ok"] = True


def mostrar_modo_demo() -> None:
    """Render demo mode controls."""
    with st.expander("Modo demo de presentación", expanded=False):
        st.markdown(
            """
            Carga un caso sintético para presentar el flujo sin audio real,
            sin datos sensibles y, si lo deseas, sin depender de OpenAI/Ollama.
            """
        )

        try:
            casos = cargar_casos_demo_cache()
        except FileNotFoundError:
            st.warning("No se encontró el dataset de casos demo.")
            return

        if not casos:
            st.warning("No hay casos demo disponibles.")
            return

        opciones = {
            f"{caso.case_id} · {caso.titulo}": caso
            for caso in casos
        }
        etiqueta = st.selectbox("Caso demo", list(opciones.keys()))
        caso = opciones[etiqueta]

        st.caption(caso.descripcion)
        st.text_area(
            "Transcripción sintética",
            value=caso.transcripcion_referencia,
            height=160,
            disabled=True,
        )

        incluir_json = st.checkbox(
            "Cargar también JSON demo para saltar la llamada a IA",
            value=caso.json_demo_path is not None,
            disabled=caso.json_demo_path is None,
        )

        if caso.json_demo_path is None:
            st.info("Este caso no tiene JSON demo; se cargará solo la transcripción.")

        if st.button("Cargar caso demo", type="primary"):
            cargar_demo_en_sesion(caso, incluir_json)
            st.success("Caso demo cargado.")
            st.rerun()


def mostrar_panel_calidad(informe: dict) -> None:
    """Render quality indicators for the generated PAyV draft."""
    calidad = evaluar_calidad_payv(informe)

    with st.expander("Panel de calidad del borrador", expanded=True):
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Campos completos",
            f"{calidad['campos_completos']}/{calidad['total_campos']}",
        )
        col2.metric(
            "Completitud",
            f"{calidad['porcentaje_completitud']}%",
        )
        col3.metric(
            "Narrativos con contenido",
            f"{calidad['narrativos_con_contenido']}/{calidad['total_narrativos']}",
        )

        if calidad["advertencias"]:
            for advertencia in calidad["advertencias"]:
                st.warning(advertencia)
        else:
            st.success("El borrador tiene una cobertura inicial razonable.")

        if calidad["recomendados_vacios"]:
            st.write("**Campos recomendados vacíos:**")
            st.write(etiquetas_campos(calidad["recomendados_vacios"]))

        if calidad["narrativos_breves"]:
            st.write("**Campos narrativos demasiado breves:**")
            st.write(etiquetas_campos(calidad["narrativos_breves"]))

        with st.expander("Ver todos los campos vacíos"):
            st.write(etiquetas_campos(calidad["campos_vacios_detalle"]))


def mostrar_panel_evidencias(evidencias: dict) -> None:
    """Render field-level evidence snippets for human review."""
    campos = campos_con_evidencia(evidencias)

    with st.expander("Trazabilidad por evidencias", expanded=False):
        if not campos:
            st.info(
                "No hay evidencias asociadas a los campos. El modelo puede no haber "
                "devuelto el bloque de evidencias o la entrevista era demasiado breve."
            )
            return

        st.write("Campos con evidencias:")
        st.write(etiquetas_campos_evidencia(campos))

        for campo in campos:
            st.markdown(f"**{campo}**")
            for fragmento in evidencias[campo]:
                st.caption(fragmento)


def mostrar_diagnostico_tecnico() -> None:
    """Render the technical diagnostics panel."""
    with st.expander("Diagnóstico técnico"):
        col1, col2 = st.columns(2)

        with col1:
            st.write("**Carpeta base:**")
            st.code(str(BASE_DIR))

            st.write("**Plantilla PDF:**")
            st.code(str(PLANTILLA_PDF))

            st.write("**Salida JSON:**")
            st.code(str(CARPETA_PAYV_JSON))

        with col2:
            st.write("**Carpeta base:**")
            st.success("Disponible") if BASE_DIR.exists() else st.error("No encontrada")

            st.write("**Plantilla PDF:**")
            st.success("Disponible") if PLANTILLA_PDF.exists() else st.error("No encontrada")

            st.write("**ffmpeg:**")
            st.success("Disponible") if verificar_ffmpeg() else st.error("No disponible")

            st.write("**OpenAI API key:**")
            st.success("Disponible") if os.getenv("OPENAI_API_KEY") else st.warning("No encontrada")

            st.write("**Ollama local:**")
            st.success(f"Disponible ({MODELO_OLLAMA})") if verificar_ollama() else st.warning("No responde")


def paso_1_audio() -> None:
    """Audio upload/recording and transcription step."""
    render_paso(
        1,
        "Grabar o subir entrevista",
        "Carga un audio ya grabado o graba desde la app. Después se transcribe en local con Whisper.",
    )
    st.header("1 · Grabar entrevista")
    st.markdown(
        """
        Graba la conversación con la persona, familia o profesional de referencia.
        Cuando termines, revisa que el audio se reproduce correctamente y pulsa
        **Transcribir entrevista**.
        """
    )

    audio_subido = st.file_uploader(
        "O sube un archivo de audio ya grabado",
        type=["wav", "mp3", "m4a", "webm"],
    )
    audio_grabado = obtener_widget_audio()
    audio_entrada = audio_subido if audio_subido is not None else audio_grabado

    if audio_entrada is None:
        st.info("Todavía no has grabado ningún audio.")
        return

    st.success("Audio cargado correctamente.")
    st.audio(audio_entrada)

    col_procesar, col_reiniciar = st.columns([1, 1])

    with col_procesar:
        procesar = st.button("Transcribir entrevista", type="primary")

    with col_reiniciar:
        if st.button("Empezar de nuevo"):
            reiniciar_flujo()
            st.rerun()

    if not procesar:
        return

    try:
        with st.spinner("Guardando audio..."):
            ruta_audio = guardar_audio_grabado(audio_entrada, CARPETA_AUDIOS)
            st.session_state["ruta_audio"] = str(ruta_audio)

        with st.spinner("Cargando modelo Whisper..."):
            modelo = cargar_modelo_whisper(MODELO_WHISPER)

        with st.spinner("Transcribiendo entrevista en local..."):
            resultado = transcribir_audio_con_whisper(ruta_audio, modelo)

        texto_transcrito = resultado["text"].strip()
        st.session_state["texto_transcrito"] = texto_transcrito

        ruta_txt = guardar_transcripcion(
            resultado,
            ruta_audio,
            CARPETA_TRANSCRIPCIONES,
        )
        st.session_state["ruta_transcripcion"] = str(ruta_txt)

        for clave in [
            "informe_payv",
            "informe_payv_revisado",
            "ruta_pdf_generado",
            "ruta_docx_generado",
            "evidencias_payv",
        ]:
            st.session_state.pop(clave, None)

        st.success("Transcripción generada correctamente. Revísala antes de generar el JSON.")
        st.write("Transcripción guardada en:")
        st.code(str(ruta_txt))

    except Exception as exc:
        st.error("No se pudo transcribir la entrevista.")
        st.exception(exc)
        st.stop()


def paso_2_generar_json() -> None:
    """Review transcription and generate structured PAyV JSON."""
    if "texto_transcrito" not in st.session_state:
        return

    st.divider()
    render_paso(
        2,
        "Corregir y revisar transcripción",
        "Corrige acentos, puntuación y errores evidentes antes de estructurar la información.",
    )
    st.header("2 · Revisar transcripción")
    st.markdown(
        """
        Revisa y corrige la transcripción antes de generar el JSON. Este paso es
        importante para nombres propios, lugares y expresiones que Whisper pueda
        haber interpretado mal.
        """
    )

    texto_revisado = st.text_area(
        "Transcripción revisable",
        value=st.session_state["texto_transcrito"],
        height=350,
    )
    st.session_state["texto_transcrito"] = texto_revisado

    st.subheader("Corrección automática de transcripción")
    st.markdown(
        """
        Puedes corregir acentos, puntuación y ortografía antes de generar el PAyV.
        La corrección debe mejorar la forma del texto sin añadir información.
        """
    )

    modo_correccion = st.radio(
        "Motor de corrección",
        ["Local con Ollama", "API de OpenAI"],
        index=0,
        horizontal=True,
        key="modo_correccion_transcripcion",
    )

    if st.button("Corregir ortografía y puntuación"):
        texto_actual = st.session_state["texto_transcrito"].strip()

        if not texto_actual:
            st.warning("No hay texto para corregir.")
            st.stop()

        try:
            if modo_correccion == "Local con Ollama":
                if not verificar_ollama():
                    st.error(
                        "Ollama no está respondiendo. Abre Ollama o ejecuta en terminal: "
                        f"ollama run {MODELO_OLLAMA}"
                    )
                    st.stop()

                with st.spinner("Corrigiendo transcripción con Ollama local..."):
                    texto_corregido = corregir_transcripcion_ollama(
                        texto_actual,
                        URL_OLLAMA,
                        MODELO_OLLAMA,
                    )
            else:
                if not os.getenv("OPENAI_API_KEY"):
                    st.error("No se ha encontrado la variable OPENAI_API_KEY.")
                    st.stop()

                with st.spinner("Corrigiendo transcripción con OpenAI..."):
                    texto_corregido = corregir_transcripcion_openai(texto_actual)

            if not texto_corregido.strip():
                st.error("La corrección devolvió un texto vacío.")
                st.stop()

            st.session_state["texto_transcrito"] = texto_corregido.strip()
            ruta_corregida = guardar_transcripcion_corregida(
                texto_corregido.strip(),
                CARPETA_TRANSCRIPCIONES,
            )
            st.session_state["ruta_transcripcion_corregida"] = str(ruta_corregida)

            for clave in [
                "informe_payv",
                "informe_payv_revisado",
                "evidencias_payv",
                "ruta_pdf_generado",
                "ruta_docx_generado",
            ]:
                st.session_state.pop(clave, None)

            st.success("Transcripción corregida. Revisa el resultado antes de generar el JSON.")
            st.write("Transcripción corregida guardada en:")
            st.code(str(ruta_corregida))
            st.rerun()

        except Exception as exc:
            st.error("No se pudo corregir la transcripción.")
            st.exception(exc)
            st.stop()

    st.subheader("Motor de estructuración del JSON")
    modo_estructuracion = st.radio(
        "Elige cómo quieres generar el JSON PAyV",
        ["Local con Ollama", "API de OpenAI"],
        index=0,
        help=(
            "Modo local: mayor privacidad, menor velocidad. "
            "Modo OpenAI: mayor velocidad/calidad, pero envía la transcripción revisada a la API."
        ),
    )

    if modo_estructuracion == "Local con Ollama":
        st.info(
            f"Modo local seleccionado. Se usará Ollama con el modelo {MODELO_OLLAMA}. "
            "La generación puede tardar varios minutos en CPU."
        )
    else:
        st.warning(
            "Modo OpenAI seleccionado. La transcripción revisada se enviará a la API de OpenAI."
        )

    if not st.button("Generar JSON desde transcripción revisada", type="primary"):
        return

    try:
        if modo_estructuracion == "Local con Ollama":
            if not verificar_ollama():
                st.error(
                    "Ollama no está respondiendo. Abre Ollama o ejecuta en terminal: "
                    f"ollama run {MODELO_OLLAMA}"
                )
                st.stop()

            with st.spinner("Estructurando información con Ollama local... Puede tardar."):
                informe = estructurar_con_ollama(
                    st.session_state["texto_transcrito"],
                    URL_OLLAMA,
                    MODELO_OLLAMA,
                )

            prefijo_json = "payv_generado_ollama_local"

        else:
            if not os.getenv("OPENAI_API_KEY"):
                st.error("No se ha encontrado la variable OPENAI_API_KEY.")
                st.stop()

            with st.spinner("Estructurando información con OpenAI..."):
                informe = estructurar_con_openai(st.session_state["texto_transcrito"])

            prefijo_json = "payv_generado_openai"

        informe_normalizado = normalizar_informe_payv(informe)
        evidencias = extraer_evidencias(informe)
        st.session_state["informe_payv"] = informe_normalizado
        st.session_state["evidencias_payv"] = evidencias
        st.session_state["procesado_ok"] = True
        st.session_state["modo_estructuracion"] = modo_estructuracion
        st.session_state.pop("informe_payv_revisado", None)
        st.session_state.pop("ruta_pdf_generado", None)
        st.session_state.pop("ruta_docx_generado", None)

        ruta_json = guardar_informe_json(
            informe_normalizado,
            CARPETA_PAYV_JSON,
            prefijo=prefijo_json,
        )

        registro_trazabilidad = crear_registro_trazabilidad(
            informe_normalizado,
            evidencias,
            st.session_state["texto_transcrito"],
            modo_estructuracion,
        )
        ruta_trazabilidad = guardar_informe_json(
            registro_trazabilidad,
            CARPETA_PAYV_JSON,
            prefijo=f"{prefijo_json}_trazabilidad",
        )

        st.success(f"JSON generado correctamente con: {modo_estructuracion}")
        st.write("JSON guardado en:")
        st.code(str(ruta_json))
        st.write("Registro de trazabilidad guardado en:")
        st.code(str(ruta_trazabilidad))

    except json.JSONDecodeError:
        st.error("El modelo respondió, pero no devolvió un JSON válido.")
        st.stop()

    except ValidationError as exc:
        mostrar_error_validacion_payv(exc)
        st.stop()

    except Exception as exc:
        st.error("No se pudo generar el JSON.")
        st.exception(exc)
        st.stop()


def paso_3_revision_humana() -> None:
    """Human review of the generated PAyV fields."""
    if "informe_payv" not in st.session_state:
        return

    st.divider()
    render_paso(
        3,
        "Revisión humana del PAyV",
        "Comprueba el borrador generado por IA, revisa calidad y evidencias, y corrige los campos.",
    )
    st.header("3 · Revisión humana antes de exportar")
    st.markdown(
        """
        Revisa los campos generados por la IA. Corrige nombres propios, lugares,
        unidad de convivencia, profesional de referencia o cualquier dato que se
        haya interpretado mal.
        """
    )

    with st.expander("Ver JSON técnico generado"):
        st.json(st.session_state["informe_payv"])

    mostrar_panel_calidad(st.session_state["informe_payv"])
    mostrar_panel_evidencias(st.session_state.get("evidencias_payv", {}))

    datos_formulario = normalizar_informe_payv(st.session_state["informe_payv"])

    with st.form("formulario_revision_payv"):
        st.subheader("Datos básicos")
        col1, col2 = st.columns(2)

        with col1:
            datos_formulario["nombreCompleto"] = st.text_input(
                ETIQUETAS_CAMPOS["nombreCompleto"],
                value=datos_formulario["nombreCompleto"],
            )
            datos_formulario["fechaNacimiento"] = st.text_input(
                ETIQUETAS_CAMPOS["fechaNacimiento"],
                value=datos_formulario["fechaNacimiento"],
            )
            datos_formulario["idiomaPreferente"] = st.text_input(
                ETIQUETAS_CAMPOS["idiomaPreferente"],
                value=datos_formulario["idiomaPreferente"],
            )
            datos_formulario["profesionalReferencia"] = st.text_input(
                ETIQUETAS_CAMPOS["profesionalReferencia"],
                value=datos_formulario["profesionalReferencia"],
            )

        with col2:
            datos_formulario["comoQuiereQueLeLlamen"] = st.text_input(
                ETIQUETAS_CAMPOS["comoQuiereQueLeLlamen"],
                value=datos_formulario["comoQuiereQueLeLlamen"],
            )
            datos_formulario["edad"] = st.text_input(
                ETIQUETAS_CAMPOS["edad"],
                value=datos_formulario["edad"],
            )
            datos_formulario["unidadConvivencia"] = st.text_input(
                ETIQUETAS_CAMPOS["unidadConvivencia"],
                value=datos_formulario["unidadConvivencia"],
            )
            datos_formulario["fechaElaboracion"] = st.text_input(
                ETIQUETAS_CAMPOS["fechaElaboracion"],
                value=datos_formulario["fechaElaboracion"],
            )

        st.subheader("Quién soy")
        for campo in [
            "resumenHistoriaVida",
            "lugarNacimientoYOtrosLugaresImportantes",
            "familiaYPersonasImportantes",
            "trabajoYRolesSignificativos",
            "aficionesGustosIntereses",
            "fortalezasYCapacidades",
            "valoresEIdentidad",
        ]:
            datos_formulario[campo] = st.text_area(
                ETIQUETAS_CAMPOS[campo],
                value=datos_formulario[campo],
                height=160,
            )

        revision_confirmada = st.form_submit_button(
            "Confirmar revisión humana",
            type="primary",
        )

    if not revision_confirmada:
        return

    try:
        datos_revisados = normalizar_informe_payv(datos_formulario)
    except ValidationError as exc:
        mostrar_error_validacion_payv(exc)
        st.stop()

    st.session_state["informe_payv_revisado"] = datos_revisados
    st.session_state.pop("ruta_pdf_generado", None)
    st.session_state.pop("ruta_docx_generado", None)

    ruta_json_revisado = guardar_informe_json(
        datos_revisados,
        CARPETA_PAYV_JSON,
        prefijo="payv_revisado_streamlit",
    )

    st.success("Revisión humana guardada correctamente.")
    st.write("JSON revisado guardado en:")
    st.code(str(ruta_json_revisado))


def _paso_4_generar_pdf_legacy() -> None:
    """Legacy PDF-only export kept as reference; the app uses DOCX/PDF export."""
    if "informe_payv_revisado" not in st.session_state:
        return

    st.divider()
    st.header("4 · Generar PDF")
    st.markdown(
        """
        La información ya ha sido revisada. Ahora puedes generar el documento PDF
        del Plan de Atención y Vida.
        """
    )

    if st.button("Generar PDF PAyV", type="primary"):
        try:
            datos_pdf = preparar_datos_pdf(st.session_state["informe_payv_revisado"])
            campos_reales_pdf = mostrar_campos_pdf(PLANTILLA_PDF)

            if not campos_reales_pdf:
                st.error("La plantilla PDF no contiene campos editables detectables.")
                st.stop()

            campos_no_encontrados = [
                campo for campo in CAMPOS_PAYV
                if campo not in campos_reales_pdf
            ]

            if campos_no_encontrados:
                st.warning("Algunos campos esperados no se han encontrado en la plantilla PDF:")
                st.write(campos_no_encontrados)

            ruta_pdf = rellenar_pdf_editable(
                PLANTILLA_PDF,
                datos_pdf,
                CARPETA_INFORMES_PDF,
            )
            st.session_state["ruta_pdf_generado"] = str(ruta_pdf)

            st.success("PDF PAyV generado correctamente.")
            st.write("PDF guardado en:")
            st.code(str(ruta_pdf))

        except Exception as exc:
            st.error("No se pudo generar el PDF.")
            st.exception(exc)

    if "ruta_pdf_generado" not in st.session_state:
        return

    ruta_pdf = Path(st.session_state["ruta_pdf_generado"])
    if ruta_pdf.exists():
        with open(ruta_pdf, "rb") as f:
            st.download_button(
                label="Descargar PDF PAyV",
                data=f,
                file_name=ruta_pdf.name,
                mime="application/pdf",
                type="primary",
            )

def paso_4_generar_documentos() -> None:
    """Generate and expose the final PDF and DOCX."""
    if "informe_payv_revisado" not in st.session_state:
        return

    st.divider()
    render_paso(
        4,
        "Generar documentos",
        "Exporta la versión final en PDF y un DOCX editable para revisión profesional.",
    )
    st.header("4 · Generar documentos")
    revisado = st.session_state["informe_payv_revisado"]
    st.download_button(
        "Descargar JSON PAyV revisado",
        json.dumps(revisado, ensure_ascii=False, indent=2),
        file_name="payv_revisado.json", mime="application/json",
    )
    trazabilidad = crear_registro_trazabilidad(
        revisado, st.session_state.get("evidencias_payv", {}),
        st.session_state.get("texto_transcrito", ""),
        st.session_state.get("modo_estructuracion", "Demo sintético"),
    )
    st.download_button(
        "Descargar JSON de trazabilidad",
        json.dumps(trazabilidad, ensure_ascii=False, indent=2),
        file_name="payv_trazabilidad.json", mime="application/json",
    )
    st.markdown(
        """
        La información ya ha sido revisada. Puedes generar el PDF como versión
        final y el DOCX como documento editable para revisión profesional.
        """
    )

    col_pdf, col_docx = st.columns(2)

    with col_pdf:
        if st.button("Generar PDF PAyV", type="primary"):
            try:
                datos_pdf = preparar_datos_pdf(st.session_state["informe_payv_revisado"])
                campos_reales_pdf = mostrar_campos_pdf(PLANTILLA_PDF)

                if not campos_reales_pdf:
                    st.error("La plantilla PDF no contiene campos editables detectables.")
                    st.stop()

                campos_no_encontrados = [
                    campo for campo in CAMPOS_PAYV
                    if campo not in campos_reales_pdf
                ]

                if campos_no_encontrados:
                    st.warning("Algunos campos esperados no se han encontrado en la plantilla PDF:")
                    st.write(campos_no_encontrados)

                ruta_pdf = rellenar_pdf_editable(
                    PLANTILLA_PDF,
                    datos_pdf,
                    CARPETA_INFORMES_PDF,
                )
                st.session_state["ruta_pdf_generado"] = str(ruta_pdf)

                st.success("PDF PAyV generado correctamente.")
                st.write("PDF guardado en:")
                st.code(str(ruta_pdf))

            except Exception as exc:
                st.error("No se pudo generar el PDF.")
                st.exception(exc)

    with col_docx:
        if st.button("Generar DOCX revisable"):
            try:
                ruta_docx = generar_docx_payv(
                    st.session_state["informe_payv_revisado"],
                    CARPETA_INFORMES_DOCX,
                )
                st.session_state["ruta_docx_generado"] = str(ruta_docx)

                st.success("DOCX revisable generado correctamente.")
                st.write("DOCX guardado en:")
                st.code(str(ruta_docx))

            except Exception as exc:
                st.error("No se pudo generar el DOCX.")
                st.exception(exc)

    if "ruta_pdf_generado" in st.session_state:
        ruta_pdf = Path(st.session_state["ruta_pdf_generado"])
        if ruta_pdf.exists():
            with open(ruta_pdf, "rb") as f:
                st.download_button(
                    label="Descargar PDF PAyV",
                    data=f,
                    file_name=ruta_pdf.name,
                    mime="application/pdf",
                    type="primary",
                )

    if "ruta_docx_generado" in st.session_state:
        ruta_docx = Path(st.session_state["ruta_docx_generado"])
        if ruta_docx.exists():
            with open(ruta_docx, "rb") as f:
                st.download_button(
                    label="Descargar DOCX revisable",
                    data=f,
                    file_name=ruta_docx.name,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )


def main() -> None:
    """Render the full Streamlit workflow."""
    render_sidebar_estado()
    render_cabecera()
    st.divider()

    mostrar_diagnostico_tecnico()
    mostrar_modo_demo()
    paso_1_audio()
    paso_2_generar_json()
    paso_3_revision_humana()
    paso_4_generar_documentos()

    st.divider()
    st.caption("Proyecto PAyV IA · Versión híbrida/local con selector Ollama/OpenAI")


if __name__ == "__main__":
    main()





