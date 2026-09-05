$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $Python)) { throw 'Crea .venv siguiendo README.md.' }
& $Python -m streamlit run (Join-Path $ProjectRoot 'app\streamlit_app.py') --server.address localhost
