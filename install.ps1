# Run in Windows PowerShell or PowerShell on Windows.
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') {
    throw 'Use install.sh on macOS or Linux.'
}

$bin = Join-Path $env:LOCALAPPDATA 'Programs\typasya'
$exe = Join-Path $bin 'typasya.exe'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('typasya-install-' + [Guid]::NewGuid())
$archive = Join-Path $temp 'typasya.zip'
$url = 'https://github.com/matsya-dev/typasya/releases/latest/download/typasya-windows-x64.zip'

if (Test-Path -LiteralPath $exe -PathType Container) {
    throw "Cannot install over the directory $exe."
}
New-Item -ItemType Directory -Path $temp | Out-Null
try {
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $temp)
    $downloaded = Join-Path $temp 'typasya.exe'
    & $downloaded --help | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'The typasya executable could not run on this system.'
    }
    New-Item -ItemType Directory -Path $bin -Force | Out-Null
    Copy-Item -LiteralPath $downloaded -Destination $exe -Force
} finally {
    Remove-Item -LiteralPath $temp -Recurse -Force
}

# Preserve unexpanded variables and the type of the existing user Path.
$key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
try {
    $rawPath = $key.GetValue('Path', $null, 'DoNotExpandEnvironmentNames')
    if (([Environment]::ExpandEnvironmentVariables([string]$rawPath) -split ';') -notcontains $bin) {
        if ($null -eq $rawPath) {
            $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
        } else {
            $kind = $key.GetValueKind('Path')
        }
        $userPath = (@($bin, $rawPath) | Where-Object { $_ }) -join ';'
        $key.SetValue('Path', $userPath, $kind)

        # Tell desktop applications to refresh their environment for future terminals.
        if (-not ('typasya.EnvironmentNotification' -as [type])) {
            Add-Type -Namespace typasya -Name EnvironmentNotification -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
public static extern IntPtr SendMessageTimeout(
    IntPtr window, uint message, UIntPtr word, string text,
    uint flags, uint timeout, out UIntPtr result);
'@
        }
        [UIntPtr]$result = [UIntPtr]::Zero
        [void][typasya.EnvironmentNotification]::SendMessageTimeout(
            [IntPtr]0xffff, 0x001a, [UIntPtr]::Zero, 'Environment', 2, 1000, [ref]$result)
    }
} finally {
    $key.Dispose()
}

if (($env:Path -split ';') -notcontains $bin) {
    $env:Path = (@($bin, $env:Path) | Where-Object { $_ }) -join ';'
}
Write-Output "Installed typasya at $exe. Run typasya to start."
