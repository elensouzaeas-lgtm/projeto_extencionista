# Compila o Gerenciador Integra para Windows.
# Antes de rodar, gere a extensão com: python scripts/build.py
# Uso: powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) {
  $csc = Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe"
}
if (-not (Test-Path $csc)) {
  throw "Compilador do .NET Framework 4 não encontrado."
}

$edgeZip = Join-Path $raiz "dist\packages\integra-2.0.0-edge.zip"
if (-not (Test-Path $edgeZip)) {
  throw "Pacote do Edge não encontrado. Rode antes: python scripts/build.py"
}

$saida = Join-Path $PSScriptRoot "IntegraGerenciador.exe"
$argumentos = @(
  "/nologo",
  "/target:winexe",
  "/optimize+",
  "/out:$saida",
  "/win32icon:$PSScriptRoot\icone.ico",
  "/win32manifest:$PSScriptRoot\app.manifest",
  "/resource:$edgeZip,Integra.extensao.zip",
  "/resource:$PSScriptRoot\boas-vindas.html,Integra.boas-vindas.html",
  "/resource:$PSScriptRoot\icone.png,Integra.icone.png",
  "/resource:$PSScriptRoot\icone.ico,Integra.icone.ico",
  "/r:System.dll",
  "/r:System.Core.dll",
  "/r:System.Drawing.dll",
  "/r:System.Windows.Forms.dll",
  "/r:System.Web.Extensions.dll",
  "/r:System.IO.Compression.dll",
  "/r:System.IO.Compression.FileSystem.dll",
  "$PSScriptRoot\IntegraGerenciador.cs"
)

& $csc $argumentos
if ($LASTEXITCODE -ne 0) {
  throw "Falha ao compilar o gerenciador (código $LASTEXITCODE)."
}
$arquivo = Get-Item $saida
Write-Output "Gerenciador compilado: $($arquivo.FullName) ($($arquivo.Length) bytes)"
