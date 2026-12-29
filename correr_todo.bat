@echo off
REM Ejecuta el análisis completo en orden y se detiene si un script falla.
REM Uso (desde la carpeta del proyecto, con el entorno virtual activado):  correr_todo.bat
REM Prueba rápida (pocas réplicas, salida en resultados_prueba):           correr_todo.bat --quick
cd /d "%~dp0"
for %%S in (00_check_env 02_descriptivos 03_correlaciones 04_multinivel 05_desempate 06_robustez 07_figuras 09_validacion_nota_ajustada 08_cifras_clave) do (
    echo.
    echo ===== %%S =====
    python -I src\%%S.py %1
    if errorlevel 1 (
        echo.
        echo *** Se detuvo en %%S. Revise resultados\logs\%%S.log ***
        exit /b 1
    )
)
echo.
echo Listo. Tablas, figuras y logs en la carpeta resultados.
