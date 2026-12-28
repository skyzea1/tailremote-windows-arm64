# Run on an isolated GitHub-hosted Windows 11 ARM64 runner.
$ErrorActionPreference = 'Stop'
if ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture -ne 'Arm64') {
    throw 'This build must be tested on native Windows ARM64.'
}
$version = $env:TAG -creplace '^v',''
$source = Join-Path $PWD 'upstream'
$dist = Join-Path $PWD 'packages'
$cache = Join-Path $env:RUNNER_TEMP 'tr'
$tools = Join-Path $env:RUNNER_TEMP 'js'
New-Item -ItemType Directory -Path $dist | Out-Null
$env:ESBUILD_VERSION = '0.28.2'
$arch = (node -p 'process.arch').Trim()
npm install --prefix $tools --no-save --ignore-scripts --no-fund --no-audit "esbuild@$env:ESBUILD_VERSION" terser@5.44.1
if ($LASTEXITCODE) { throw 'Failed to install JS tools' }
$env:ESBUILD_PATH = Join-Path $tools "node_modules\@esbuild\win32-$arch\esbuild.exe"
$env:TERSER_PATH = Join-Path $tools 'node_modules\.bin\terser.cmd'
if ((& $env:ESBUILD_PATH --version).Trim() -ne $env:ESBUILD_VERSION) { throw 'Wrong esbuild' }

python port.py $source $env:TAG $env:GITHUB_REPOSITORY
if ($LASTEXITCODE) { throw 'Port failed' }
& "$source\windows\build.ps1" -Architecture ARM64 -Version $version -Cache $cache -UnitTests
if ($LASTEXITCODE) { throw 'Compile failed' }
& "$source\windows\release.ps1" -Architecture ARM64 -Version $version -Cache $cache -OutputDir $dist -SkipBuild
if ($LASTEXITCODE) { throw 'Packaging failed' }
foreach ($suffix in @('.zip','-setup.exe')) {
    Move-Item -LiteralPath (Join-Path $dist "TailRemote-$version-windows-ARM64$suffix") -Destination (Join-Path $dist "TailRemote-windows-arm64$suffix")
}
# The Python launcher used by release.ps1 can differ from CMake's interpreter.
$plan = ctest --test-dir "$cache\build-ARM64" -C Release --show-only=json-v1 | ConvertFrom-Json
$test = $plan.tests | Where-Object { $_.name -eq 'test_package_payload' }
if (-not $test.command) { throw 'Missing package test' }
$testPython = $test.command[0]
& $testPython -m pip install --disable-pip-version-check -r "$source\windows\requirements-release.txt"
if ($LASTEXITCODE) { throw 'Package test dependency installation failed' }
ctest --test-dir "$cache\build-ARM64" -C Release --timeout 90 --no-tests=error --output-on-failure
if ($LASTEXITCODE) { throw 'Windows ARM64 unit tests failed' }
python verify.py
if ($LASTEXITCODE) { throw 'Package validation failed' }
