param([string]$Root='G:\Atelier',[string]$Library='E:\AI\models',[int]$Port=8199)
$ErrorActionPreference='Stop'
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {throw "Port $Port already in use"}
$env:HF_HOME="$Root\hf"
$env:HF_HUB_OFFLINE='1'
$env:TORCH_HOME="$Root\torch"
$env:PYTHONNOUSERSITE='1'
$env:PYTORCH_CUDA_ALLOC_CONF='backend:cudaMallocAsync'
$paths=''
foreach($pair in @(@('atelier',"$Root\models"),@('library',$Library))){
    if(!(Test-Path -LiteralPath $pair[1])) {continue}
    $base=$pair[1].Replace('\','/')
    $paths+="$($pair[0]):`n    base_path: $base`n"
    foreach($type in 'checkpoints','text_encoders','clip','diffusion_models','unet','loras','lora','clip_vision','vae','controlnet','upscale_models','audio_encoders','latent_upscale_models','geometry_estimation','background_removal'){
        $key=switch ($type){'lora' {'loras'} 'clip' {'text_encoders'} 'unet' {'diffusion_models'} default {$type}}
        if ($pair[0] -eq "library" -and $type -eq "text_encoders") {$paths+="    text_encoders: |`n        clip`n        text_encoders`n";continue}
        if ($key -ne $type) {continue}
        $paths+="    ${key}: |`n        $type`n"
        if ($key -eq 'text_encoders') {$paths+="        clip`n"}
        if ($key -eq 'loras') {$paths+="        lora`n"}
        if ($key -eq 'diffusion_models') {$paths+="        unet`n"}
    }
}
$paths | Set-Content -Encoding utf8 "$Root\paths.yaml"
$argsList=@('main.py','--listen','127.0.0.1','--port',$Port,'--disable-auto-launch','--disable-all-custom-nodes','--offline','--disable-metadata','--fast-disk','--reserve-vram','2','--use-pytorch-cross-attention','--extra-model-paths-config',("`"$Root\paths.yaml`""),'--output-directory',("`"$Root\output`""),'--input-directory',("`"$Root\input`""))
$p=Start-Process -FilePath "$Root\env\Scripts\python.exe" -ArgumentList $argsList -WorkingDirectory "$Root\ComfyUI" -RedirectStandardError "$Root\service.log" -RedirectStandardOutput "$Root\stdout.log" -WindowStyle Hidden -PassThru
$p.Id | Set-Content "$Root\server.pid"
$listener=Start-Process -FilePath "$Root\env\Scripts\python.exe" -ArgumentList @("`"$PSScriptRoot\idle_release.py`"","--port",$Port,"--pid",$p.Id) -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardError "$Root\idle-release.log" -PassThru
$listener.Id | Set-Content "$Root\idle-release.pid"
for($i=0;$i -lt 90;$i++){
    if ($p.HasExited){Get-Content "$Root\service.log" -Tail 25;throw "Service exited"}
    try{$s=Invoke-RestMethod "http://127.0.0.1:$Port/api/system_stats";$s.devices[0].name;return}catch{Start-Sleep -Seconds 1}
}
throw 'Service startup timed out'
