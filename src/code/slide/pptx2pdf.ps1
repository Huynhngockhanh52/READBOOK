# Slide step 5: PowerPoint (COM) saves one PPTX as PDF. Called by src/code/slide/pdf.py, not by hand.
# Keep this file ASCII: Windows PowerShell 5.1 reads a .ps1 without BOM in the ANSI code page.
#
#   -Src      the PPTX (absolute path), opened read-only and without a window
#   -Out      the PDF to write (absolute path, a temporary name; pdf.py renames it)
#   -PidFile  where to write the PID of the PowerPoint this script started, so that only this one is ever killed
#
# pdf.py only calls this script when no POWERPNT.EXE is running, so the PowerPoint found right after
# New-Object is ours - unless the user started PowerPoint in between: then COM attaches to theirs, which is
# visible, and the script leaves it alone (no PID, no Quit) and exits with code 3 (pdf.py: "PowerPoint dang mo").
# PowerPoint runs a single instance: if the user opens a file meanwhile it opens inside ours, so Quit() is
# called only when no presentation is left open.
param(
  [Parameter(Mandatory = $true)][string]$Src,
  [Parameter(Mandatory = $true)][string]$Out,
  [Parameter(Mandatory = $true)][string]$PidFile
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$code = 0
$app = $null
$ours = $false
try {
  $app = New-Object -ComObject PowerPoint.Application
  if ($app.Visible -eq -1) {
    # msoTrue: a PowerPoint with a window, i.e. the user's one
    [Console]::Error.WriteLine('PowerPoint is open (visible): not touching it')
    $code = 3
  } else {
    $ours = $true
    $own = Get-Process -Name POWERPNT -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($own) { [IO.File]::WriteAllText($PidFile, [string]$own.Id) }
    # ReadOnly = msoTrue (-1), Untitled = msoFalse (0), WithWindow = msoFalse (0)
    $pres = $app.Presentations.Open($Src, -1, 0, 0)
    try {
      $pres.SaveAs($Out, 32)    # 32 = ppSaveAsPDF
    } finally {
      $pres.Close()
    }
  }
} catch {
  [Console]::Error.WriteLine($_.Exception.Message)
  $code = 1
} finally {
  if ($app -ne $null) {
    if ($ours) {
      try {
        if ($app.Presentations.Count -eq 0) { $app.Quit() }
      } catch {
        [Console]::Error.WriteLine($_.Exception.Message)
      }
    }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
  }
}
exit $code
