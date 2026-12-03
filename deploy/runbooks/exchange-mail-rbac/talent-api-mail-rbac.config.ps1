# Shared constants for the talent-api (DijiTalentFlow portal OTP) Exchange RBAC scripts. Dot-sourced; changes nothing.
# Identities are each environment's talent-api SYSTEM-ASSIGNED managed identity (the one
# DefaultAzureCredential selects: no AZURE_CLIENT_ID is set on talent-api). Never the shared
# user-assigned id-dijione-<env> identity. Not secrets - public object identifiers.
# Re-check before use:  az containerapp show -g rg-dijione-<env> -n talent-api --query identity.principalId
#                       az ad sp show --id <principalId> --query appId

$SharedMailbox = 'appassistant@dijitalteam.com'
# The tenant's existing one-mailbox scope. Exchange Online refuses a second scope with an identical
# filter ("Use the existing management scope instead of creating a new one"), so every sender of
# appassistant@ (DijiBirthday, CustomerPortalV2, Zapier, talent-api) references this one scope.
# Each service still has its OWN identity and OWN role assignment. These scripts never create,
# edit or remove this scope.
$MailboxScopeName = 'DijiApps-AppAssistant-Mailbox-Scope'
$MailboxScopeFilter = "PrimarySmtpAddress -eq '$SharedMailbox'"
$BirthdayScopeName = $MailboxScopeName

$TalentApiIdentities = @{
  Dev  = @{ AppId = '83d94c95-75da-4008-a31e-42a62e09e06c'; ObjectId = 'bb7587ea-3331-4af0-adc1-ff71d25710fb'; DisplayName = 'DijiTalentFlow-Dev-API-MI';  Assignment = 'DijiTalentFlow-Dev-MailSend' }
  Uat  = @{ AppId = '41a5600a-779b-4845-9dd7-657553bab9a0'; ObjectId = '4f3ab0f6-0611-4497-941d-9bf239e88a4f'; DisplayName = 'DijiTalentFlow-Uat-API-MI';  Assignment = 'DijiTalentFlow-Uat-MailSend' }
  Prod = @{ AppId = '06c8d0e8-7cce-4f6d-aaba-0f38f91d517c'; ObjectId = '694d97a7-4a65-472c-994a-3c2e078d2600'; DisplayName = 'DijiTalentFlow-Prod-API-MI'; Assignment = 'DijiTalentFlow-Prod-MailSend' }
}

function Test-ScopeFilter([string]$filter) {
  # Accept only a single equality on the shared mailbox (quote style / spacing / case tolerant).
  $norm = ($filter -replace '\s+', ' ').Trim().ToLower() -replace '"', "'"
  return $norm -eq "primarysmtpaddress -eq '$SharedMailbox'"
}

function Get-TalentApiExchangeSp([string]$appId) {
  # Exactly zero or one Exchange service principal per AppId; anything else is unexpected state.
  $found = @(Get-ServicePrincipal | Where-Object { $_.AppId -eq $appId })
  if ($found.Count -gt 1) { throw "Multiple Exchange service principals for AppId $appId - stop; review manually." }
  if ($found.Count -eq 1) { return $found[0] }
  return $null
}

function Test-IsAssignee($assignment, $sp) {
  # Exchange may report the assignee by display name, identity, object id or app id, on either
  # RoleAssigneeName or RoleAssignee; accept any of those forms, nothing else.
  $known = @($sp.DisplayName, "$($sp.Identity)", "$($sp.ObjectId)", "$($sp.AppId)") | Where-Object { $_ }
  foreach ($prop in 'RoleAssigneeName', 'RoleAssignee') {
    if ($assignment.PSObject.Properties[$prop] -and "$($assignment.$prop)" -in $known) { return $true }
  }
  return $false
}

function Get-ExoObjectOrNull([scriptblock]$lookup) {
  # First-run safe lookup: "not found" -> $null; any other error (auth, throttling) still stops.
  try { return & $lookup }
  catch {
    if ("$_" -match "couldn't be found|could not be found|was not found|ManagementObjectNotFound") { return $null }
    throw
  }
}

function Get-GraphPaged([string]$url) {
  # Follows @odata.nextLink; throws on any az failure (fail closed).
  $items = @()
  while ($url) {
    $json = az rest --method get --url $url -o json 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $json) { throw "az rest failed: $url" }
    $page = $json | ConvertFrom-Json
    $items += @($page.value)
    $url = if ($page.PSObject.Properties['@odata.nextLink']) { $page.'@odata.nextLink' } else { $null }
  }
  return ,$items
}

function Test-InScope($result) {
  # Exchange Online returns InScope as the STRING 'True'/'False'; a non-empty string is truthy in
  # PowerShell, so never test it directly. Anything other than an exact true is "not in scope".
  return "$($result.InScope)".Trim() -eq 'True'
}
