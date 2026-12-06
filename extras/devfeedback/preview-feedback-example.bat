@echo off
rem Ejemplo de .bat para una build de desarrollo con la herramienta de feedback.
rem En partida, N (o L3+R3 en un mando) abre la caja: escribe, marca en rojo con el raton y Enter guarda.
rem Los informes van a la carpeta feedback-inbox que esta junto a la carpeta de este .bat.
rem Pon este .bat junto a rednukem-dev.exe, la ROM y los demas archivos del juego.
cd /d "%~dp0"
start "" rednukem-dev.exe -noinstancechecking -feedbackdir "%~dp0..\feedback-inbox"
