#!/usr/bin/env python3
"""
Packages the complete Czech translation for Higurashi When They Cry Hou - Ch.1 Onikakushi (07th-Mod)
into a clean, standalone Windows GUI installer inside:
  E:\Higurashi Překlad\Překlad\Instalator\

Includes:
  - Instalovat_Cestinu.bat  (double-click launcher)
  - instalator.ps1          (native Windows Forms GUI installer & uninstaller, zero dependencies)
  - CTI_ME.txt              (Czech README / instructions)
  - data\                   (clean patch payload: Update\*.txt, tips.json, CG\*, sharedassets0.assets)
"""

import os
import glob
import shutil

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
GAME_DATA = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data"
INST_DIR = os.path.join(WORK_ROOT, "Instalator")
DATA_PAYLOAD = os.path.join(INST_DIR, "data")


PS1_INSTALLER = r'''#Requires -Version 5.1
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

[System.Windows.Forms.Application]::EnableVisualStyles()

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PayloadDir = Join-Path $ScriptRoot "data"

function Find-HigurashiFolder {
    $candidates = @(
        "C:\Program Files (x86)\Steam\steamapps\common\Higurashi When They Cry",
        "C:\Program Files\Steam\steamapps\common\Higurashi When They Cry",
        "D:\SteamLibrary\steamapps\common\Higurashi When They Cry",
        "E:\SteamLibrary\steamapps\common\Higurashi When They Cry",
        "D:\Games\Higurashi When They Cry",
        "E:\Higurashi Překlad\Higurashi When They Cry"
    )
    foreach ($drv in [System.IO.DriveInfo]::GetDrives()) {
        if ($drv.IsReady -and $drv.DriveType -eq 'Fixed') {
            $candidates += Join-Path $drv.RootDirectory.FullName "SteamLibrary\steamapps\common\Higurashi When They Cry"
            $candidates += Join-Path $drv.RootDirectory.FullName "Steam\steamapps\common\Higurashi When They Cry"
        }
    }
    foreach ($c in ($candidates | Select-Object -Unique)) {
        if (Test-Path -LiteralPath (Join-Path $c "HigurashiEp01.exe")) {
            return $c
        }
    }
    return ""
}

$form = New-Object System.Windows.Forms.Form
$form.Text = "Čeština – Higurashi When They Cry Hou: Ch.1 Onikakushi (07th-Mod)"
$form.Size = New-Object System.Drawing.Size(620, 460)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(245, 245, 247)

$fontTitle = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$fontBold  = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Bold)
$fontNorm  = New-Object System.Drawing.Font("Segoe UI", 9.5)

$lblTitle = New-Object System.Windows.Forms.Label
$lblTitle.Text = "Instalátor českého překladu"
$lblTitle.Font = $fontTitle
$lblTitle.Location = New-Object System.Drawing.Point(20, 16)
$lblTitle.AutoSize = $true
$form.Controls.Add($lblTitle)

$lblSub = New-Object System.Windows.Forms.Label
$lblSub.Text = "Higurashi When They Cry Hou – Ch.1 Onikakushi (plně kompatibilní s 07th-Modem)"
$lblSub.Font = $fontNorm
$lblSub.ForeColor = [System.Drawing.Color]::FromArgb(80, 80, 90)
$lblSub.Location = New-Object System.Drawing.Point(22, 44)
$lblSub.AutoSize = $true
$form.Controls.Add($lblSub)

$lblPath = New-Object System.Windows.Forms.Label
$lblPath.Text = "Složka s nainstalovanou hrou (obsahující HigurashiEp01.exe):"
$lblPath.Font = $fontBold
$lblPath.Location = New-Object System.Drawing.Point(22, 82)
$lblPath.AutoSize = $true
$form.Controls.Add($lblPath)

$txtPath = New-Object System.Windows.Forms.TextBox
$txtPath.Location = New-Object System.Drawing.Point(22, 106)
$txtPath.Size = New-Object System.Drawing.Size(462, 26)
$txtPath.Font = $fontNorm
$txtPath.Text = Find-HigurashiFolder
$form.Controls.Add($txtPath)

$btnBrowse = New-Object System.Windows.Forms.Button
$btnBrowse.Text = "Procházet..."
$btnBrowse.Location = New-Object System.Drawing.Point(492, 104)
$btnBrowse.Size = New-Object System.Drawing.Size(96, 28)
$btnBrowse.Font = $fontNorm
$btnBrowse.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "Vyberte složku se hrou Higurashi When They Cry"
    if (Test-Path -LiteralPath $txtPath.Text) { $dlg.SelectedPath = $txtPath.Text }
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        $txtPath.Text = $dlg.SelectedPath
    }
})
$form.Controls.Add($btnBrowse)

$chkBackup = New-Object System.Windows.Forms.CheckBox
$chkBackup.Text = "Vytvořit zálohu původních souborů (doporučeno – umožní snadnou odinstalaci)"
$chkBackup.Checked = $true
$chkBackup.Font = $fontNorm
$chkBackup.Location = New-Object System.Drawing.Point(22, 146)
$chkBackup.AutoSize = $true
$form.Controls.Add($chkBackup)

$chkUI = New-Object System.Windows.Forms.CheckBox
$chkUI.Text = "Nainstalovat české menu, UI a textovou grafiku (sharedassets0.assets + CG)"
$chkUI.Checked = $true
$chkUI.Font = $fontNorm
$chkUI.Location = New-Object System.Drawing.Point(22, 174)
$chkUI.AutoSize = $true
$form.Controls.Add($chkUI)

$chkCompile = New-Object System.Windows.Forms.CheckBox
$chkCompile.Text = "Po instalaci rovnou překompilovat skripty (rychlejší první spuštění hry)"
$chkCompile.Checked = $true
$chkCompile.Font = $fontNorm
$chkCompile.Location = New-Object System.Drawing.Point(22, 202)
$chkCompile.AutoSize = $true
$form.Controls.Add($chkCompile)

$txtLog = New-Object System.Windows.Forms.TextBox
$txtLog.Multiline = $true
$txtLog.ReadOnly = $true
$txtLog.ScrollBars = "Vertical"
$txtLog.Location = New-Object System.Drawing.Point(22, 236)
$txtLog.Size = New-Object System.Drawing.Size(566, 118)
$txtLog.Font = New-Object System.Drawing.Font("Consolas", 8.5)
$txtLog.Text = "Připraveno k instalaci. Vyberte složku se hrou a klikněte na Nainstalovat češtinu."
$form.Controls.Add($txtLog)

$progress = New-Object System.Windows.Forms.ProgressBar
$progress.Location = New-Object System.Drawing.Point(22, 362)
$progress.Size = New-Object System.Drawing.Size(566, 18)
$form.Controls.Add($progress)

function Add-Log($msg) {
    $txtLog.AppendText("`r`n$msg")
    $txtLog.SelectionStart = $txtLog.Text.Length
    $txtLog.ScrollToCaret()
    [System.Windows.Forms.Application]::DoEvents()
}

$btnInstall = New-Object System.Windows.Forms.Button
$btnInstall.Text = "Nainstalovat češtinu"
$btnInstall.Location = New-Object System.Drawing.Point(22, 390)
$btnInstall.Size = New-Object System.Drawing.Size(185, 32)
$btnInstall.Font = $fontBold
$btnInstall.BackColor = [System.Drawing.Color]::FromArgb(180, 30, 30)
$btnInstall.ForeColor = [System.Drawing.Color]::White
$btnInstall.FlatStyle = "Flat"
$form.Controls.Add($btnInstall)

$btnUninstall = New-Object System.Windows.Forms.Button
$btnUninstall.Text = "Odinstalovat (obnovit zálohu)"
$btnUninstall.Location = New-Object System.Drawing.Point(218, 390)
$btnUninstall.Size = New-Object System.Drawing.Size(210, 32)
$btnUninstall.Font = $fontNorm
$form.Controls.Add($btnUninstall)

$btnClose = New-Object System.Windows.Forms.Button
$btnClose.Text = "Zavřít"
$btnClose.Location = New-Object System.Drawing.Point(492, 390)
$btnClose.Size = New-Object System.Drawing.Size(96, 32)
$btnClose.Font = $fontNorm
$btnClose.Add_Click({ $form.Close() })
$form.Controls.Add($btnClose)

$btnInstall.Add_Click({
    $gameDir = $txtPath.Text.Trim()
    $exePath = Join-Path $gameDir "HigurashiEp01.exe"
    $dataDir = Join-Path $gameDir "HigurashiEp01_Data"
    $saDir   = Join-Path $dataDir "StreamingAssets"
    $updDir  = Join-Path $saDir "Update"
    $compDir = Join-Path $saDir "CompiledUpdateScripts"
    $bakDir  = Join-Path $dataDir "_backup_pred_cestinou"

    if (-not (Test-Path -LiteralPath $exePath)) {
        [System.Windows.Forms.MessageBox]::Show("Ve zvolené složce nebyl nalezen soubor HigurashiEp01.exe!", "Chyba", "OK", "Error") | Out-Null
        return
    }
    if (-not (Test-Path -LiteralPath $updDir)) {
        [System.Windows.Forms.MessageBox]::Show("Ve zvolené složce nebyl nalezen 07th-Mod (chybí StreamingAssets\Update). Nainstalujte prosím nejprve 07th-Mod.", "Chyba", "OK", "Warning") | Out-Null
        return
    }
    if (-not (Test-Path -LiteralPath $PayloadDir)) {
        [System.Windows.Forms.MessageBox]::Show("Chybí složka s daty překladu (data).", "Chyba", "OK", "Error") | Out-Null
        return
    }

    $btnInstall.Enabled = $false
    $btnUninstall.Enabled = $false
    $progress.Value = 5
    $txtLog.Text = "Zahajuji instalaci češtiny..."

    try {
        if ($chkBackup.Checked -and -not (Test-Path -LiteralPath $bakDir)) {
            Add-Log "Vytvářím zálohu původních souborů do _backup_pred_cestinou..."
            New-Item -ItemType Directory -Path $bakDir -Force | Out-Null
            Copy-Item -LiteralPath $updDir -Destination (Join-Path $bakDir "Update") -Recurse -Force
            if (Test-Path -LiteralPath (Join-Path $dataDir "tips.json")) {
                Copy-Item -LiteralPath (Join-Path $dataDir "tips.json") -Destination (Join-Path $bakDir "tips.json") -Force
            }
            if (Test-Path -LiteralPath (Join-Path $dataDir "sharedassets0.assets")) {
                Copy-Item -LiteralPath (Join-Path $dataDir "sharedassets0.assets") -Destination (Join-Path $bakDir "sharedassets0.assets") -Force
            }
            foreach ($sub in @("text", "scenario", "tips")) {
                $srcCg = Join-Path $saDir "CG\$sub"
                if (Test-Path -LiteralPath $srcCg) {
                    Copy-Item -LiteralPath $srcCg -Destination (Join-Path $bakDir "CG_$sub") -Recurse -Force
                }
            }
            Add-Log "Záloha hotova."
        } elseif (Test-Path -LiteralPath $bakDir) {
            Add-Log "Záloha původních souborů již existuje (ponechávám beze změny)."
        }
        $progress.Value = 25

        Add-Log "Kopíruji české herní skripty (Update)..."
        Copy-Item -Path (Join-Path $PayloadDir "Update\*.txt") -Destination $updDir -Force
        Add-Log "Kopíruji české názvy tipů (tips.json)..."
        Copy-Item -LiteralPath (Join-Path $PayloadDir "tips.json") -Destination (Join-Path $dataDir "tips.json") -Force
        $progress.Value = 50

        if ($chkUI.Checked) {
            Add-Log "Kopíruji české grafické texty (CG\text, CG\scenario, CG\tips)..."
            foreach ($sub in @("text", "scenario", "tips")) {
                $pSub = Join-Path $PayloadDir "CG\$sub"
                $dSub = Join-Path $saDir "CG\$sub"
                if (Test-Path -LiteralPath $pSub) {
                    New-Item -ItemType Directory -Path $dSub -Force | Out-Null
                    Copy-Item -Path (Join-Path $pSub "*.png") -Destination $dSub -Force
                }
            }
            $pAssets = Join-Path $PayloadDir "sharedassets0.assets"
            if (Test-Path -LiteralPath $pAssets) {
                Add-Log "Kopíruji české textury rozhraní a menu (sharedassets0.assets)..."
                Copy-Item -LiteralPath $pAssets -Destination (Join-Path $dataDir "sharedassets0.assets") -Force
            }
        }
        $progress.Value = 75

        if (Test-Path -LiteralPath $compDir) {
            Add-Log "Mažu starou keš zkompilovaných skriptů (CompiledUpdateScripts)..."
            Get-ChildItem -LiteralPath $compDir -Filter "*.mg" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
        }
        $progress.Value = 85

        if ($chkCompile.Checked) {
            Add-Log "Kompiluji české skripty pomocí herního enginu (může trvat několik sekund)..."
            $p = Start-Process -FilePath $exePath -ArgumentList "quitaftercompile", "-nosteam", "-batchmode", "-nographics" -WorkingDirectory $gameDir -PassThru -Wait
            Add-Log "Kompilace dokončena (návratový kód: $($p.ExitCode))."
        }

        $progress.Value = 100
        Add-Log "HOTOVO! Český překlad byl úspěšně nainstalován."
        [System.Windows.Forms.MessageBox]::Show("Český překlad byl úspěšně nainstalován!`n`nHru nyní můžete normálně spustit.", "Instalace dokončena", "OK", "Information") | Out-Null
    } catch {
        Add-Log "CHYBA: $($_.Exception.Message)"
        [System.Windows.Forms.MessageBox]::Show("Při instalaci došlo k chybě:`n$($_.Exception.Message)", "Chyba", "OK", "Error") | Out-Null
    } finally {
        $btnInstall.Enabled = $true
        $btnUninstall.Enabled = $true
    }
})

$btnUninstall.Add_Click({
    $gameDir = $txtPath.Text.Trim()
    $dataDir = Join-Path $gameDir "HigurashiEp01_Data"
    $saDir   = Join-Path $dataDir "StreamingAssets"
    $updDir  = Join-Path $saDir "Update"
    $compDir = Join-Path $saDir "CompiledUpdateScripts"
    $bakDir  = Join-Path $dataDir "_backup_pred_cestinou"

    if (-not (Test-Path -LiteralPath $bakDir)) {
        [System.Windows.Forms.MessageBox]::Show("Ve složce hry nebyla nalezena záloha (_backup_pred_cestinou).", "Záloha nenalezena", "OK", "Warning") | Out-Null
        return
    }
    $ans = [System.Windows.Forms.MessageBox]::Show("Opravdu chcete odinstalovat češtinu a obnovit původní soubory ze zálohy?", "Odinstalovat češtinu", "YesNo", "Question")
    if ($ans -ne [System.Windows.Forms.DialogResult]::Yes) { return }

    $btnInstall.Enabled = $false
    $btnUninstall.Enabled = $false
    $progress.Value = 10
    $txtLog.Text = "Obnovuji původní soubory ze zálohy..."

    try {
        Copy-Item -Path (Join-Path $bakDir "Update\*") -Destination $updDir -Force
        if (Test-Path -LiteralPath (Join-Path $bakDir "tips.json")) {
            Copy-Item -LiteralPath (Join-Path $bakDir "tips.json") -Destination (Join-Path $dataDir "tips.json") -Force
        }
        if (Test-Path -LiteralPath (Join-Path $bakDir "sharedassets0.assets")) {
            Copy-Item -LiteralPath (Join-Path $bakDir "sharedassets0.assets") -Destination (Join-Path $dataDir "sharedassets0.assets") -Force
        }
        foreach ($sub in @("text", "scenario", "tips")) {
            $bSub = Join-Path $bakDir "CG_$sub"
            if (Test-Path -LiteralPath $bSub) {
                Copy-Item -Path (Join-Path $bSub "*") -Destination (Join-Path $saDir "CG\$sub") -Force
            }
        }
        if (Test-Path -LiteralPath $compDir) {
            Get-ChildItem -LiteralPath $compDir -Filter "*.mg" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
        }
        $progress.Value = 100
        Add-Log "Původní soubory byly úspěšně obnoveny!"
        [System.Windows.Forms.MessageBox]::Show("Čeština byla odinstalována a původní soubory byly obnoveny.", "Hotovo", "OK", "Information") | Out-Null
    } catch {
        Add-Log "CHYBA: $($_.Exception.Message)"
        [System.Windows.Forms.MessageBox]::Show("Chyba při obnově:`n$($_.Exception.Message)", "Chyba", "OK", "Error") | Out-Null
    } finally {
        $btnInstall.Enabled = $true
        $btnUninstall.Enabled = $true
    }
})

[void]$form.ShowDialog()
'''

BAT_LAUNCHER = """@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0instalator.ps1"
"""

README_CZ = """========================================================================
  ČESKÝ PŘEKLAD: Higurashi When They Cry Hou – Ch.1 Onikakushi
  Kompatibilní s 07th-Modem (japonský dabing + necenzurovaný obsah)
========================================================================

CO PŘEKLAD OBSAHUJE:
- Kompletní český překlad celého hlavního příběhu (Prolog, Den 0, Kapitoly 1–11)
- Všech 20 Tipů (včetně názvů v menu i karet odemykání)
- Omake (Závěrečná debata postav / All-Cast Review Session)
- Plná podpora obou větví 07th-Modu (necenzurovaná PC verze vm00 i dabovaná PS3 verze vm0x)
- Kompletně přeložené menu, rozhraní (UI), nastavení, ukládání a dialogová okna
- České textové grafiky (báseň Fredericy Bernkastel, úvodní obrazovky, monology, klávesové zkratky, "LŽEŠ!")
- Japonský dabing, časování a pohyb rtů zůstávají 100% zachovány

POŽADAVKY:
- Nainstalovaná hra Higurashi When They Cry Hou – Ch.1 Onikakushi (Steam / MangaGamer / GOG)
- Nainstalovaný 07th-Mod (včetně UI balíčku a skriptů)

JAK NAINSTALOVAT:
1. Spusťte soubor "Instalovat_Cestinu.bat".
2. Zkontrolujte nebo vyberte složku s nainstalovanou hrou (obsahující HigurashiEp01.exe).
3. Klikněte na "Nainstalovat češtinu".
4. Instalátor automaticky zazálohuje původní soubory a překompiluje české skripty.
5. Spusťte hru jako obvykle (v nastavení hry ponechte zvolený jazyk "Čeština" / původně English).

ODINSTALACE:
Spusťte znovu "Instalovat_Cestinu.bat" a klikněte na "Odinstalovat (obnovit zálohu)".
"""


def build_installer():
    os.makedirs(DATA_PAYLOAD, exist_ok=True)
    upd_dst = os.path.join(DATA_PAYLOAD, "Update")
    os.makedirs(upd_dst, exist_ok=True)

    # Copy all translated Update/*.txt from game dir (after full injection & compile verification)
    src_upd = os.path.join(GAME_DATA, "StreamingAssets", "Update")
    cnt_txt = 0
    for fp in glob.glob(os.path.join(src_upd, "*.txt")):
        shutil.copy2(fp, os.path.join(upd_dst, os.path.basename(fp)))
        cnt_txt += 1

    # Copy translated tips.json
    shutil.copy2(os.path.join(GAME_DATA, "tips.json"), os.path.join(DATA_PAYLOAD, "tips.json"))

    # Copy translated CG text/scenario/tips
    cg_src_root = os.path.join(WORK_ROOT, "work", "cg_cz")
    cnt_cg = 0
    for sub in ["text", "scenario", "tips"]:
        sdir = os.path.join(cg_src_root, sub)
        ddir = os.path.join(DATA_PAYLOAD, "CG", sub)
        os.makedirs(ddir, exist_ok=True)
        for fp in glob.glob(os.path.join(sdir, "*.png")):
            shutil.copy2(fp, os.path.join(ddir, os.path.basename(fp)))
            cnt_cg += 1

    # Copy packed Czech sharedassets0.assets
    shutil.copy2(os.path.join(WORK_ROOT, "work", "sharedassets0.assets"),
                 os.path.join(DATA_PAYLOAD, "sharedassets0.assets"))

    # Write installer scripts & README (PowerShell 5.1 requires UTF-8 WITH BOM to parse Czech chars!)
    with open(os.path.join(INST_DIR, "instalator.ps1"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(PS1_INSTALLER)
    with open(os.path.join(INST_DIR, "Instalovat_Cestinu.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(BAT_LAUNCHER)
    with open(os.path.join(INST_DIR, "CTI_ME.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(README_CZ)

    print(f"Built standalone Czech installer at: {INST_DIR}")
    print(f"  Payload: {cnt_txt} scripts, tips.json, {cnt_cg} CG PNGs, sharedassets0.assets")


if __name__ == "__main__":
    build_installer()
