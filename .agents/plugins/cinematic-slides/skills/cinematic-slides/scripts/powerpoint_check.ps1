<#
.SYNOPSIS
  Open a deck in real PowerPoint, read back what PowerPoint actually loaded,
  and export the Full HD MP4 that promo_clip.py needs.

.DESCRIPTION
  Needs Windows with PowerPoint 2019, 2021 or 365. The deck itself is never
  changed (it is opened read-only).
  1. Opens the deck without a window. If PowerPoint refuses it (the file would
     need "Repair"), the script stops with exit code 2.
  2. Lists every slide's transition (named where the code is known, e.g. Morph
     3954 and Fade 3849 in PowerPoint 365; 0 = none),
     its duration and auto-advance, and the effects PowerPoint loaded in the
     main and the click-triggered sequences. With -Manifest (check/manifest.json
     from check_deck.py) it compares each slide with what the builder wrote and
     flags any transition, auto-advance or effect PowerPoint dropped (exit 3).
  3. With -Video, exports an MP4 (1080p, 30 fps; slides without their own
     timing stay -SecondsPerSlide seconds) and waits until PowerPoint finishes.
  4. With -Pdf, also saves a PDF.
  Exit codes: 0 fine, 2 PowerPoint would not open the deck, 3 read-back or
  export problems, 4 PowerPoint not available.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File powerpoint_check.ps1 -Deck work\deck\Talk.pptx -Manifest work\check\manifest.json -Video work\deck\Talk.mp4
#>
param(
  [Parameter(Mandatory = $true)][string]$Deck,
  [string]$Manifest,
  [string]$Video,
  [string]$Pdf,
  [int]$SecondsPerSlide = 4,
  [int]$Height = 1080,
  [int]$Fps = 30,
  [int]$Quality = 85,
  [int]$TimeoutMinutes = 30
)
$ErrorActionPreference = 'Stop'

function Get-FullPath([string]$p) {
  return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($p)
}

# PpEntryEffect codes seen in PowerPoint 365 (16.0); others are printed as numbers
$TransitionNames = @{ 0 = 'none'; 3849 = 'Fade'; 3954 = 'Morph' }
function Get-TransitionName([int]$code) {
  if ($TransitionNames.ContainsKey($code)) { return "{0} ({1})" -f $TransitionNames[$code], $code }
  return "code $code"
}

$deckPath = (Resolve-Path -LiteralPath $Deck).Path
$expected = $null
if ($Manifest) {
  $expected = @((Get-Content -LiteralPath $Manifest -Raw -Encoding UTF8 | ConvertFrom-Json).slides)
}

$ppt = $null
$pres = $null
$problems = @()
$code = 0
try {
  $ppt = New-Object -ComObject PowerPoint.Application
} catch {
  Write-Host "FAIL: PowerPoint is not installed or cannot be started: $($_.Exception.Message)"
  exit 4
}

try {
  $ppt.DisplayAlerts = 1   # ppAlertsNone: no dialogs, so a broken file fails instead of prompting
  try {
    # Open(FileName, ReadOnly, Untitled, WithWindow); msoTrue = -1, msoFalse = 0
    $pres = $ppt.Presentations.Open($deckPath, -1, 0, 0)
  } catch {
    Write-Host "FAIL: PowerPoint could not open the deck (it would ask to repair it): $($_.Exception.Message)"
    $code = 2
  }

  if ($code -eq 0) {
    $n = $pres.Slides.Count
    Write-Host ("Opened {0}: {1} slide(s) in PowerPoint {2}" -f (Split-Path $deckPath -Leaf), $n, $ppt.Version)
    if ($expected -and $expected.Count -ne $n) {
      $problems += "slide count: manifest has $($expected.Count), PowerPoint has $n"
    }
    for ($i = 1; $i -le $n; $i++) {
      $s = $pres.Slides.Item($i)
      $t = $s.SlideShowTransition
      $main = $s.TimeLine.MainSequence.Count
      $inter = 0
      for ($k = 1; $k -le $s.TimeLine.InteractiveSequences.Count; $k++) {
        $inter += $s.TimeLine.InteractiveSequences.Item($k).Count
      }
      if ($t.AdvanceOnTime -eq -1) { $adv = "{0:N1} s" -f $t.AdvanceTime } else { $adv = "on click" }
      Write-Host ("  slide {0}: transition {1}, {2:N1} s, advance {3}, {4} effect(s) + {5} click-triggered" -f `
          $i, (Get-TransitionName $t.EntryEffect), $t.Duration, $adv, $main, $inter)
      if ($expected -and $i -le $expected.Count) {
        $e = $expected[$i - 1]
        if ($e.transition -and $e.transition -ne 'none' -and $t.EntryEffect -eq 0) {
          $problems += "slide ${i}: the $($e.transition) transition did not load"
        }
        if ($null -ne $e.advance -and $t.AdvanceOnTime -ne -1) {
          $problems += "slide ${i}: auto-advance after $($e.advance) s did not load"
        }
        if ($main -ne [int]$e.main_effects) {
          $problems += "slide ${i}: $($e.main_effects) effect(s) written, PowerPoint loaded $main"
        }
        if ($inter -ne [int]$e.interactive_effects) {
          $problems += "slide ${i}: $($e.interactive_effects) click-triggered effect(s) written, PowerPoint loaded $inter"
        }
      }
    }

    if ($Video) {
      $videoPath = Get-FullPath $Video
      Write-Host "Exporting video to $videoPath (this takes a while) ..."
      # CreateVideo(FileName, UseTimingsAndNarrations, DefaultSlideDuration, VertResolution, FramesPerSecond, Quality)
      $pres.CreateVideo($videoPath, $true, $SecondsPerSlide, $Height, $Fps, $Quality)
      $deadline = (Get-Date).AddMinutes($TimeoutMinutes)
      do {
        Start-Sleep -Seconds 2
        $st = $pres.CreateVideoStatus   # PpMediaTaskStatus: 1 in progress, 2 queued, 3 done, 4 failed
      } while (($st -eq 1 -or $st -eq 2) -and (Get-Date) -lt $deadline)
      if ($st -eq 3 -and (Test-Path -LiteralPath $videoPath)) {
        Write-Host "Video: $videoPath"
      } else {
        $problems += "video export did not finish (status $st); use File > Export > Create a Video instead"
      }
    }

    if ($Pdf) {
      $pdfPath = Get-FullPath $Pdf
      $pres.SaveAs($pdfPath, 32)   # ppSaveAsPDF
      Write-Host "PDF: $pdfPath"
    }

    if ($problems.Count -gt 0) {
      Write-Host ""
      Write-Host "PROBLEMS ($($problems.Count)):"
      foreach ($p in $problems) { Write-Host "  - $p" }
      $code = 3
    } else {
      Write-Host ""
      if ($expected) { Write-Host "OK: PowerPoint loaded every transition and effect the builder wrote" }
      else { Write-Host "OK: PowerPoint opened the deck (pass -Manifest to compare effect counts)" }
    }
  }
} finally {
  if ($pres) { $pres.Close() }
  if ($ppt -and $ppt.Presentations.Count -eq 0) { $ppt.Quit() }
  if ($ppt) { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) }
}
exit $code
