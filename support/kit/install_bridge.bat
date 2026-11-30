@echo off
set PATH=C:\Users\csccs\node-v20.19.0-win-x64;%PATH%
cd /d C:\Users\csccs\node-v20.19.0-win-x64
call npm.cmd install -g --prefix C:\Users\csccs\node-v20.19.0-win-x64 @gair/sii-cli > C:\Users\csccs\npm3.log 2>&1
echo BRIDGE_INSTALL_DONE >> C:\Users\csccs\npm3.log
