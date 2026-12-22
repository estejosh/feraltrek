# Daily worker, step 2: rebuild site, check payments, send digest (on digest day), metrics, log, push.
# Unquoted -Note text used to keep only its first word (log lines "Two", "12"); join the rest back in.
param([string]$Note = "daily run", [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest)
if ($Rest) { $Note = (@($Note) + $Rest) -join ' ' }
if ($Note.Trim().Length -lt 15) { $Note = "$Note (short note: worker should say items summarized/skipped and plan step done)" }
$ErrorActionPreference = 'Continue'
Set-Location (Split-Path $PSScriptRoot -Parent)
$out = @()
$out += & "$PSScriptRoot\set_domain.ps1" 2>&1
$out += python scripts\build_site.py 2>&1
$out += python scripts\ping_feeds.py 2>&1
$out += python scripts\nostr_post.py 2>&1
$out += python scripts\check_payments.py 2>&1
$out += python scripts\subscribe.py 2>&1
$out += python scripts\send_digest.py 2>&1
$out += python scripts\send_unlock_email.py 2>&1
$out += python scripts\metrics_history.py 2>&1
$out += python scripts\metrics.py 2>&1
$out | ForEach-Object { "$_" }
$month = (Get-Date).ToString('yyyy-MM'); New-Item -ItemType Directory -Force log | Out-Null
Add-Content "log\$month.md" ("- {0}: {1} | {2}" -f (Get-Date).ToString('yyyy-MM-dd HH:mm'), $Note, (($out | Select-Object -Last 4) -join ' / '))
# Commit locally only. push.ps1 was retired on 2 Dec; a Ferryman job pushes main to Forgejo after a secret scan.
git add -A
if (git diff --cached --name-only) { git commit -q -m "daily: $Note" } else { "nothing to commit" }
