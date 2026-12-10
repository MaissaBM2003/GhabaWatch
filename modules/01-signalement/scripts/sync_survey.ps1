<#
.SYNOPSIS
    Synchronise le formulaire Survey123 « Signaler un feu » depuis Survey123 Connect vers le dépôt.

.DESCRIPTION
    1. Cherche GW_signaler_feu.xlsx dans le dossier de travail de Survey123 Connect
       (« My Survey Designs », sous %USERPROFILE%\ArcGIS ou sous Documents\ArcGIS).
    2. Compare son contenu (empreinte SHA-256) avec modules/01-signalement/survey123/GW_signaler_feu.xlsx.
    3. S'il est identique : ne fait rien.
       Sinon : copie le fichier, commite UNIQUEMENT ce fichier sur feature/signalement-citoyen et pousse.

.PARAMETER Source
    Chemin du fichier XLSForm à copier (facultatif, sinon recherche automatique).

.PARAMETER NoPush
    Commite sans pousser vers GitHub.

.EXAMPLE
    .\modules\01-signalement\scripts\sync_survey.ps1
#>
[CmdletBinding()]
param(
    [string]$Source,
    [switch]$NoPush
)

$ErrorActionPreference = 'Stop'

$Branche  = 'feature/signalement-citoyen'
$Message  = 'Met à jour le formulaire Survey123'
$NomForm  = 'GW_signaler_feu'

# Racine du dépôt : ce script est dans modules/01-signalement/scripts/
$Racine      = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$Destination = Join-Path $Racine "modules\01-signalement\survey123\$NomForm.xlsx"
$CheminGit   = "modules/01-signalement/survey123/$NomForm.xlsx"

function Invoke-Git {
    & git -C $Racine @args
    if ($LASTEXITCODE -ne 0) { throw "La commande 'git $($args -join ' ')' a échoué (code $LASTEXITCODE)." }
}

# --- 1. Trouver le fichier source -------------------------------------------
if (-not $Source) {
    $Relatif   = "ArcGIS\My Survey Designs\$NomForm\$NomForm.xlsx"
    $Candidats = @(
        (Join-Path $env:USERPROFILE $Relatif),
        (Join-Path ([Environment]::GetFolderPath('MyDocuments')) $Relatif),
        (Join-Path $env:USERPROFILE "Documents\$Relatif")
    )
    $Source = $Candidats | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $Source) {
        Write-Error ("Formulaire introuvable. Emplacements essayés :`n  " + ($Candidats -join "`n  ") +
                     "`nUtilisez -Source <chemin> pour l'indiquer.")
    }
} elseif (-not (Test-Path -LiteralPath $Source)) {
    Write-Error "Fichier source introuvable : $Source"
}
Write-Host "Source      : $Source"
Write-Host "Destination : $Destination"

# --- 2. Vérifier la branche Git ----------------------------------------------
$BrancheActuelle = (& git -C $Racine branch --show-current).Trim()
if ($BrancheActuelle -ne $Branche) {
    Write-Error "Vous êtes sur la branche '$BrancheActuelle'. Passez sur '$Branche' (git switch $Branche) puis relancez."
}

# --- 3. Comparer -------------------------------------------------------------
# Lecture en mode partagé : fonctionne même si Survey123 Connect ou Excel garde le fichier ouvert.
# (On lit la dernière version ENREGISTRÉE : pensez à sauvegarder dans Excel avant de synchroniser.)
function Read-SharedBytes([string]$Chemin) {
    $flux = [IO.File]::Open($Chemin, 'Open', 'Read', 'ReadWrite, Delete')
    try {
        $tampon = New-Object byte[] $flux.Length
        $lu = 0
        while ($lu -lt $tampon.Length) {
            $n = $flux.Read($tampon, $lu, $tampon.Length - $lu)
            if ($n -le 0) { break }
            $lu += $n
        }
        return ,$tampon
    } finally { $flux.Dispose() }
}
function Get-BytesHash([byte[]]$Octets) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Octets)) } finally { $sha.Dispose() }
}

try {
    $OctetsSource = Read-SharedBytes $Source
} catch {
    Write-Error "Impossible de lire le fichier source : $($_.Exception.Message)"
}
$HashSource = Get-BytesHash $OctetsSource
$HashDest   = if (Test-Path -LiteralPath $Destination) { Get-BytesHash (Read-SharedBytes $Destination) } else { '' }

if ($HashSource -eq $HashDest) {
    Write-Host "Aucun changement : le formulaire est déjà à jour." -ForegroundColor Green
    exit 0
}

# --- 4. Copier, commiter, pousser ---------------------------------------------
[IO.File]::WriteAllBytes($Destination, $OctetsSource)
Write-Host "Formulaire copié (le contenu a changé)." -ForegroundColor Yellow

Invoke-Git add -- $CheminGit
# Ne commite que le formulaire, même si d'autres fichiers sont indexés.
Invoke-Git commit -m $Message --only -- $CheminGit
Invoke-Git log -1 --format='Commit %h : %s'

if ($NoPush) {
    Write-Host "Commit créé, push non effectué (-NoPush)."
} else {
    Invoke-Git push origin $Branche
    Write-Host "Formulaire synchronisé et poussé sur $Branche." -ForegroundColor Green
}
