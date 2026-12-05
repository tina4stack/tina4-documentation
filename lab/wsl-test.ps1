# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
#
# Run lab/wsl-test inside WSL from Windows:
#   powershell -ExecutionPolicy Bypass -File lab\wsl-test.ps1 <python|php|ruby|nodejs> [ref] [extra args]
# $env:TINA4_WSL_DISTRO picks the distro (default: Ubuntu). Exit status is the suite's.
param([Parameter(Mandatory = $true, Position = 0)][string]$Framework,
      [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest)

$distro = if ($env:TINA4_WSL_DISTRO) { $env:TINA4_WSL_DISTRO } else { 'Ubuntu' }
$script = (& wsl.exe -d $distro -- wslpath -a ($PSScriptRoot -replace '\', '/') ) + '/wsl-test'
& wsl.exe -d $distro -- bash $script $Framework @Rest
exit $LASTEXITCODE
