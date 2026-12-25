param([ValidateSet('Dynamic','Large','Static','Check','Restore')][string]$Mode='Dynamic')
$ErrorActionPreference='Stop'
$roles=@('Arrow','Help','AppStarting','Wait','Crosshair','IBeam','NWPen','No','SizeNS','SizeWE','SizeNWSE','SizeNESW','SizeAll','UpArrow','Hand','Pin','Person')
$names=@('','Scheme Source')+$roles
$dest=Join-Path $env:LOCALAPPDATA 'WanzhouPixelPolishedCursors'
$backup=Join-Path $dest 'PreviousCursorSettings.json'
$reg='Control Panel\Cursors'
$log=Join-Path $PSScriptRoot 'Compatibility-Report.txt'
# Each report includes role, format and numerical Win32 error only, not user paths.
Set-Content -LiteralPath $log -Value ('Wanzhou cursor compatibility test | '+(Get-Date -Format s)) -Encoding UTF8
function Say([string]$message) {
 Write-Host $message
 Add-Content -LiteralPath $log -Value $message -Encoding UTF8
}
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class NativeCursorCompat {
 [DllImport("user32.dll", EntryPoint="LoadCursorFromFileW", CharSet=CharSet.Unicode, SetLastError=true, ExactSpelling=true)]
 public static extern IntPtr LoadCursorFromFile(string path);
 [DllImport("user32.dll", EntryPoint="LoadImageW", CharSet=CharSet.Unicode, SetLastError=true, ExactSpelling=true)]
 public static extern IntPtr LoadImage(IntPtr instance, string path, uint type, int cx, int cy, uint flags);
 [DllImport("user32.dll", SetLastError=true)]
 public static extern bool DestroyCursor(IntPtr cursor);
 [DllImport("user32.dll", SetLastError=true)]
 public static extern bool SystemParametersInfo(uint action, uint param, IntPtr data, uint flags);
 [DllImport("user32.dll")]
 public static extern int GetSystemMetrics(int index);
}
'@
function Test-DefaultCursor([string]$Path) {
 if(-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
  return [pscustomobject]@{OK=$false;Detail='file missing'}
 }
 # Both APIs use default cursor dimensions, as documented by Microsoft.
 $h=[NativeCursorCompat]::LoadCursorFromFile($Path)
 $e1=[Runtime.InteropServices.Marshal]::GetLastWin32Error()
 if($h -ne [IntPtr]::Zero) {
  [void][NativeCursorCompat]::DestroyCursor($h)
  return [pscustomobject]@{OK=$true;Detail='LoadCursorFromFileW=OK'}
 }
 $h=[NativeCursorCompat]::LoadImage([IntPtr]::Zero,$Path,2,0,0,0x50)
 $e2=[Runtime.InteropServices.Marshal]::GetLastWin32Error()
 if($h -ne [IntPtr]::Zero) {
  [void][NativeCursorCompat]::DestroyCursor($h)
  return [pscustomobject]@{OK=$true;Detail="LoadImageW(DEFAULTSIZE)=OK; first API error=$e1"}
 }
 # Record the original test behavior and explicit-size behavior, but neither
 # substitutes for successfully loading a system-default cursor.
 $h=[NativeCursorCompat]::LoadImage([IntPtr]::Zero,$Path,2,0,0,0x10)
 $e3=[Runtime.InteropServices.Marshal]::GetLastWin32Error()
 $old=if($h -ne [IntPtr]::Zero) {
  [void][NativeCursorCompat]::DestroyCursor($h); 'OK'
 } else {"error=$e3"}
 $w=[NativeCursorCompat]::GetSystemMetrics(13)
 $hgt=[NativeCursorCompat]::GetSystemMetrics(14)
 $w=[Math]::Max(1,$w);$hgt=[Math]::Max(1,$hgt)
 $h=[NativeCursorCompat]::LoadImage([IntPtr]::Zero,$Path,2,$w,$hgt,0x10)
 $e4=[Runtime.InteropServices.Marshal]::GetLastWin32Error()
 $explicit=if($h -ne [IntPtr]::Zero){
  [void][NativeCursorCompat]::DestroyCursor($h);'OK'
 }else{"error=$e4"}
 return [pscustomobject]@{OK=$false; Detail="LoadCursorFromFileW=$e1; LoadImageW(DEFAULTSIZE)=$e2; old test $old; explicit size $explicit"}
}
function Test-Set([string]$Folder,[string]$Ext,[string]$Label) {
 $pass=$true
 Say "Testing $Label..."
 foreach($r in $roles) {
  $p=Join-Path $Folder "$r.$Ext"
  $result=Test-DefaultCursor $p
  if(-not $result.OK){$pass=$false}
  $state=if($result.OK){'PASS'}else{'FAIL'}
  Say "[$state] $Label/$r.$Ext : $($result.Detail)"
 }
 return $pass
}
function Refresh-Cursors {
 $result=[NativeCursorCompat]::SystemParametersInfo(0x57,0,[IntPtr]::Zero,3)
 $errorCode=[Runtime.InteropServices.Marshal]::GetLastWin32Error()
 if(-not $result){
  Say "Windows did not refresh automatically (error $errorCode). Open main.cpl > Pointers, then select the compatible scheme and Apply."
  return $false
 }
 return $true
}
function Get-Snapshot($key) {
 $currentNames=@($key.GetValueNames())
 foreach($n in $names){
  if($currentNames -contains $n){
   [pscustomobject]@{Name=$n;Exists=$true;Kind=$key.GetValueKind($n).ToString();Value=$key.GetValue($n,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)}
  }else{[pscustomobject]@{Name=$n;Exists=$false;Kind='String';Value=$null}}
 }
}
function Restore-Snapshot($key,$values) {
 foreach($row in $values){
  if($row.Exists){
   $kind=[Microsoft.Win32.RegistryValueKind][Enum]::Parse([Microsoft.Win32.RegistryValueKind],[string]$row.Kind)
   $val=$row.Value
   if($kind -eq [Microsoft.Win32.RegistryValueKind]::DWord){$val=[int]$val}
   if($kind -eq [Microsoft.Win32.RegistryValueKind]::QWord){$val=[long]$val}
   if($kind -eq [Microsoft.Win32.RegistryValueKind]::MultiString){$val=[string[]]$val}
   if($kind -eq [Microsoft.Win32.RegistryValueKind]::Binary){$val=[byte[]]$val}
   $key.SetValue([string]$row.Name,$val,$kind)
  }else{$key.DeleteValue([string]$row.Name,$false)}
 }
}
if($Mode -eq 'Restore'){
 if(-not(Test-Path -LiteralPath $backup)){throw 'No prior-settings backup found for this package. Choose the default scheme in main.cpl.'}
 $key=[Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($reg)
 try {
  $values=Get-Content -LiteralPath $backup -Raw -Encoding UTF8|ConvertFrom-Json
  Restore-Snapshot $key $values
  [void](Refresh-Cursors)
  Say 'Previous cursor registry settings restored.'
 }finally{$key.Close()}
 exit 0
}
$cursorWidth=[NativeCursorCompat]::GetSystemMetrics(13)
$cursorHeight=[NativeCursorCompat]::GetSystemMetrics(14)
Say "System cursor metrics: $cursorWidth x $cursorHeight"
$sysAni=Get-ChildItem -LiteralPath (Join-Path $env:WINDIR 'Cursors') -Filter '*.ani' -File -ErrorAction SilentlyContinue | Select-Object -First 1
if($sysAni){
 $systemResult=Test-DefaultCursor $sysAni.FullName
 Say "Built-in ANI control: $($sysAni.Name) success=$($systemResult.OK) $($systemResult.Detail)"
}
$staticSrc=Join-Path $PSScriptRoot 'Cursors'
if(-not (Test-Set $staticSrc 'cur' 'Static')){throw 'A static asset failed Windows validation. Nothing was changed; send Compatibility-Report.txt.'}
$Selected=$null
if($Mode -ne 'Static'){
 # Try the multi-resolution pixel files first, then
 # single-image frames at 32, 48 and 64 pixels.
 # Preserve all original pixel frames, durations and hotspots in every format.
 $order=@('Multi','Single48','Single64','Single32')
 if($cursorWidth -le 40){$order=@('Multi','Single32','Single48','Single64')}
 if($Mode -eq 'Large'){$order=@('Single96','Single64','Multi','Single48','Single32')}
 foreach($variant in $order){
  if(Test-Set (Join-Path $PSScriptRoot $variant) 'ani' $variant){
   $Selected=$variant
   Say "PASS: all 17 animated cursors accepted using $Selected."
   break
  }
 }
 if(-not $Selected){throw 'No animated format passed native Windows loading. No cursor settings were changed. Please send Compatibility-Report.txt.'}
 if($Mode -eq 'Check'){Say "CHECK COMPLETE: $Selected is supported. No changes were made. Run Install-Animated.cmd.";exit 0}
}
# Native tests succeeded before copying or changing the registry.
New-Item -ItemType Directory -Path $dest -Force|Out-Null
$staticDest=Join-Path $dest 'Static'
New-Item -ItemType Directory -Path $staticDest -Force|Out-Null
foreach($r in $roles){Copy-Item -LiteralPath (Join-Path $staticSrc "$r.cur") -Destination $staticDest -Force}
$staticPaths=@(foreach($r in $roles){Join-Path $staticDest "$r.cur"})
$dynamicPaths=@()
if($Selected){
 $dynamicDest=Join-Path $dest $Selected
 New-Item -ItemType Directory -Path $dynamicDest -Force|Out-Null
 foreach($r in $roles){Copy-Item -LiteralPath (Join-Path (Join-Path $PSScriptRoot $Selected) "$r.ani") -Destination $dynamicDest -Force}
 $dynamicPaths=@(foreach($r in $roles){Join-Path $dynamicDest "$r.ani"})
 # Verify the final installation location too before committing the scheme.
 if(-not(Test-Set $dynamicDest 'ani' 'Installed')){throw 'The copied ANI files did not pass validation. No cursor settings were changed.'}
}
$key=[Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($reg)
$schemes=[Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("$reg\Schemes")
try{
 $before=@(Get-Snapshot $key)
 if(-not(Test-Path -LiteralPath $backup)){$before|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $backup -Encoding UTF8}
 $staticName='Wanzhou - Pixel Polished V4 (Static)'
 $dynamicName=if($Mode -eq 'Large'){'Wanzhou - Pixel Polished V4 (Large)'}else{'Wanzhou - Pixel Polished V4 (Animated)'}
 $paths=$staticPaths;$schemeName=$staticName
 if($Mode -in @('Dynamic','Large')){$paths=$dynamicPaths;$schemeName=$dynamicName}
 try{
  $schemes.SetValue($staticName,($staticPaths -join ','),[Microsoft.Win32.RegistryValueKind]::String)
  if($Selected){$schemes.SetValue($dynamicName,($dynamicPaths -join ','),[Microsoft.Win32.RegistryValueKind]::String)}
  for($i=0;$i -lt $roles.Count;$i++){
   $key.SetValue($roles[$i],$paths[$i],[Microsoft.Win32.RegistryValueKind]::String)
  }
  $key.SetValue('',$schemeName,[Microsoft.Win32.RegistryValueKind]::String)
  $key.SetValue('Scheme Source',1,[Microsoft.Win32.RegistryValueKind]::DWord)
  if(Refresh-Cursors){Say "APPLIED: $schemeName"}
  else{Say "SAVED: $schemeName. If not visible, apply it in main.cpl > Pointers."}
  Say 'Restore-Previous.cmd restores the previous pointer settings.'
 }catch{
  Restore-Snapshot $key $before
  [void](Refresh-Cursors)
  throw
 }
}finally{$schemes.Close();$key.Close()}
