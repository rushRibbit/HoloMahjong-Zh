param([string]$Game='D:\Games\HoloMahjong')
$ErrorActionPreference='Stop'
$rt=(Get-ChildItem -LiteralPath "$env:ProgramFiles\dotnet\shared\Microsoft.NETCore.App" -Directory | Where-Object Name -Like '6.0.*' | Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1).FullName
$sdk=(Get-ChildItem -LiteralPath "$env:ProgramFiles\dotnet\sdk" -Directory | Where-Object { Test-Path -LiteralPath "$($_.FullName)\Roslyn\bincore\csc.dll" } | Sort-Object Name -Descending | Select-Object -First 1).FullName
if(!$rt -or !$sdk){throw 'Requires .NET 6 runtime and a .NET SDK.'}
$refs=@('System.Private.CoreLib.dll','System.Runtime.dll','netstandard.dll','System.Collections.dll','System.Security.Cryptography.Algorithms.dll','System.Security.Cryptography.Primitives.dll','System.Runtime.InteropServices.dll','System.IO.FileSystem.dll' | ForEach-Object { "-r:$rt\$_" })
foreach($f in @('core\BepInEx.Core.dll','core\BepInEx.Unity.IL2CPP.dll','core\Il2CppInterop.Runtime.dll','interop\Il2Cppmscorlib.dll','interop\UnityEngine.CoreModule.dll')){
    $r=Join-Path "$Game\BepInEx" $f
    if(!(Test-Path -LiteralPath $r)){throw "Missing reference: $r"}
    $refs += "-r:$r"
}
[IO.Directory]::CreateDirectory("$PSScriptRoot\build") | Out-Null
dotnet "$sdk\Roslyn\bincore\csc.dll" -nologo -noconfig -nostdlib+ -optimize+ -deterministic+ -target:library "-out:$PSScriptRoot\build\HoloMahjong.PureZh.Atlas.dll" @refs "$PSScriptRoot\AtlasLocalizer.cs"
if($LASTEXITCODE -ne 0){throw "Compiler exited $LASTEXITCODE"}
