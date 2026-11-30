Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot 'env\Scripts\python.exe'
$script = Join-Path $PSScriptRoot 'whisper_stt1.py'
$clips = @(
    '.\audio_clips\hebrew\audio_10@21-07-2026_02-15-25.ogg'
    '.\audio_clips\hebrew\audio_12@21-08-2026_17-29-40.ogg'
    '.\audio_clips\hebrew\audio_13@21-08-2026_17-31-18.ogg'
    '.\audio_clips\hebrew\audio_14@31-08-2026_22-57-05.ogg'
    '.\audio_clips\hebrew\audio_18@16-10-2026_16-40-01.ogg'
    '.\audio_clips\hebrew\audio_20@22-10-2026_23-08-03.ogg'
    '.\audio_clips\hebrew\audio_22@03-11-2026_00-48-44.ogg'
    '.\audio_clips\hebrew\audio_23@04-11-2026_12-54-21.ogg'
    '.\audio_clips\hebrew\audio_24@08-11-2026_20-05-32.ogg'
    '.\audio_clips\hebrew\audio_25@11-11-2026_18-56-12.ogg'
    '.\audio_clips\hebrew\audio_26@16-11-2026_18-37-25.ogg'
    '.\audio_clips\hebrew\audio_27@21-11-2026_00-17-05.ogg'
    '.\audio_clips\hebrew\audio_28@25-11-2026_11-11-49.ogg'
    '.\audio_clips\hebrew\audio_2@02-06-2026_20-28-36.ogg'
    '.\audio_clips\hebrew\audio_3@04-06-2026_17-05-12.ogg'
    '.\audio_clips\hebrew\audio_4@06-06-2026_23-02-14.ogg'
    '.\audio_clips\hebrew\audio_5@14-06-2026_01-26-05.ogg'
    '.\audio_clips\hebrew\audio_7@22-06-2026_06-00-48.ogg'
)

if (-not (Test-Path -LiteralPath $python)) {
    throw "Python executable not found: $python"
}
if (-not (Test-Path -LiteralPath $script)) {
    throw "Whisper script not found: $script"
}

Write-Host "Running whisper_stt1.py on $($clips.Count) recordings..."
& $python $script @clips
if ($LASTEXITCODE -ne 0) {
    throw "whisper_stt1.py exited with code $LASTEXITCODE"
}