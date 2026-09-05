"""Reusable Streamlit UI helpers."""

import streamlit as st


def aplicar_estilos() -> None:
    """Apply a restrained visual layer for the Streamlit app."""
    st.markdown(
        """
        <style>
        :root {
            --payv-blue: #1f6f8b;
            --payv-teal: #2f9e9b;
            --payv-ink: #1f2933;
            --payv-muted: #64748b;
            --payv-soft: #f4f8fb;
            --payv-line: #d8e2ea;
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3rem;
            max-width: 1180px;
        }

        h1, h2, h3 {
            color: var(--payv-ink);
            letter-spacing: 0;
        }

        div[data-testid="stSidebar"] {
            background: #f7fafc;
            border-right: 1px solid var(--payv-line);
        }

        .payv-hero {
            border: 1px solid var(--payv-line);
            border-left: 6px solid var(--payv-blue);
            border-radius: 8px;
            background: linear-gradient(180deg, #ffffff 0%, var(--payv-soft) 100%);
            padding: 1.25rem 1.35rem;
            margin-bottom: 1.1rem;
        }

        .payv-title {
            font-size: 2rem;
            line-height: 1.15;
            font-weight: 750;
            margin: 0;
            color: var(--payv-ink);
        }

        .payv-subtitle {
            color: var(--payv-muted);
            font-size: 1.03rem;
            margin-top: .35rem;
            margin-bottom: 0;
        }

        .payv-chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: .45rem;
            margin-top: .9rem;
        }

        .payv-chip {
            border: 1px solid #c9dbe7;
            border-radius: 999px;
            padding: .22rem .58rem;
            font-size: .82rem;
            color: #255366;
            background: #ffffff;
        }

        .payv-note {
            border: 1px solid #cfe7e5;
            background: #f3fbfa;
            border-radius: 8px;
            padding: .85rem 1rem;
            color: #234e52;
            margin: .8rem 0 1rem 0;
        }

        .payv-step-card {
            border: 1px solid var(--payv-line);
            border-radius: 8px;
            padding: 1rem 1.1rem;
            background: #ffffff;
            margin: .65rem 0 1rem 0;
        }

        .payv-step-label {
            color: var(--payv-blue);
            font-size: .84rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: .2rem;
        }

        .payv-step-title {
            font-size: 1.22rem;
            font-weight: 700;
            margin: 0;
            color: var(--payv-ink);
        }

        .payv-step-help {
            color: var(--payv-muted);
            margin-top: .35rem;
            margin-bottom: 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_cabecera() -> None:
    """Render the app hero header."""
    st.markdown(
        """
        <div class="payv-hero">
            <p class="payv-title">Escriba digital PAyV</p>
            <p class="payv-subtitle">
                De entrevista en audio a borrador revisable de Plan de Atención y Vida.
            </p>
            <div class="payv-chip-row">
                <span class="payv-chip">Transcripción</span>
                <span class="payv-chip">Corrección</span>
                <span class="payv-chip">JSON validado</span>
                <span class="payv-chip">Evidencias</span>
                <span class="payv-chip">PDF/DOCX</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="payv-note">
            Documento generado con apoyo de IA. Debe revisarse y consensuarse con
            la persona, familia/personas allegadas y equipo profesional.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_paso(numero: int, titulo: str, ayuda: str) -> None:
    """Render a consistent visual heading for a workflow step."""
    st.markdown(
        f"""
        <div class="payv-step-card">
            <div class="payv-step-label">Paso {numero}</div>
            <p class="payv-step-title">{titulo}</p>
            <p class="payv-step-help">{ayuda}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_estado() -> None:
    """Render project navigation and state summary in the sidebar."""
    with st.sidebar:
        st.markdown("### Escriba digital PAyV")
        st.caption("Flujo de trabajo")

        pasos = [
            ("Demo", "caso_demo" in st.session_state),
            ("Audio / texto", "texto_transcrito" in st.session_state),
            ("JSON PAyV", "informe_payv" in st.session_state),
            ("Revisión humana", "informe_payv_revisado" in st.session_state),
            ("PDF", "ruta_pdf_generado" in st.session_state),
            ("DOCX", "ruta_docx_generado" in st.session_state),
        ]

        for nombre, completo in pasos:
            icono = "OK" if completo else "--"
            st.write(f"`{icono}` {nombre}")

        st.divider()
        st.caption("Salidas principales")
        st.write("JSON validado")
        st.write("Registro de evidencias")
        st.write("PDF cumplimentado")
        st.write("DOCX revisable")

        st.divider()
        st.caption("Uso recomendado")
        st.write("Para demo: carga un caso sintético con JSON demo.")


