<#
.SYNOPSIS
    PowerShell script to interact with Pure Storage FlashArray REST API v2.45.
.DESCRIPTION
    - Logs in using API token.
    - Retrieves fleet information.
    - Gets fleet members and extracts their names.
    - Uses member names to query volumes and hosts.
#>

# Disable SSL certificate verification (not recommended for production use)
#Add-Type @"
#using System.Net;
#using System.Security.Cryptography.X509Certificates;
#public class TrustAllCertsPolicy : ICertificatePolicy {
#    public bool CheckValidationResult(
#        ServicePoint srvPoint, X509Certificate certificate,
#        WebRequest request, int certificateProblem) {
#        return true;
#    }
#}
#"@
#[System.Net.ServicePointManager]::CertificatePolicy = New-Object TrustAllCertsPolicy

# API base URL and token
$baseUrl = "https://10.21.204.131/api/2.45"
$apiToken = "366a220f-c563-f660-54d0-a48532628005"

# Common headers
$headers = @{
    "api-token" = $apiToken
}

# Helper function for error checking
function Check-ApiResponse {
    param(
        [Parameter(Mandatory)]
        $Response,
        [string]$Action = ""
    )
    if ($null -eq $Response) {
        Write-Error "No response received for $Action."
        exit 1
    }
}

# Login and get x-auth-token
try {
    $loginResponse = Invoke-RestMethod -Uri "$baseUrl/login" -Method Post -Headers $headers -SkipCertificateCheck
    Check-ApiResponse $loginResponse "login"
}
catch {
    Write-Error "Login request failed: $_"
    exit 1
}

# Get x-auth-token from response headers
$xAuthToken = $null
if ($loginResponse.PSObject.Properties['x-auth-token']) {
    $xAuthToken = $loginResponse.PSObject.Properties['x-auth-token'].Value
}
elseif ($loginResponse.Headers -and $loginResponse.Headers['x-auth-token']) {
    $xAuthToken = $loginResponse.Headers['x-auth-token']
}

if (-not $xAuthToken) {
    Write-Error "x-auth-token not found in login response headers."
    exit 1
}

# Add x-auth-token to headers for subsequent requests
$headers["x-auth-token"] = $xAuthToken

# Get fleets
try {
    $fleetsResponse = Invoke-RestMethod -Uri "$baseUrl/fleets" -Method Get -Headers $headers -SkipCertificateCheck
    Check-ApiResponse $fleetsResponse "fleets"
}
catch {
    Write-Error "Fleets request failed: $_"
    exit 1
}

if (-not $fleetsResponse.items -or $fleetsResponse.items.Count -eq 0) {
    Write-Error "No fleets found."
    exit 1
}

$fleetName = $fleetsResponse.items[0].name
Write-Host "Fleet Name: $fleetName"

# Get fleet members
try {
    $membersUrl = "$baseUrl/fleets/members?fleet_names=$fleetName"
    $membersResponse = Invoke-RestMethod -Uri $membersUrl -Method Get -Headers $headers -SkipCertificateCheck
    Check-ApiResponse $membersResponse "fleet members"
}
catch {
    Write-Error "Fleet members request failed: $_"
    exit 1
}

if (-not $membersResponse.items -or $membersResponse.items.Count -eq 0) {
    Write-Error "No fleet members found."
    exit 1
}

# Extract member names (structure may differ from Python, check API response)
$VAR_RESULTS = @()
foreach ($item in $membersResponse.items) {
    if ($item.member -and $item.member.name) {
        $VAR_RESULTS += $item.member.name
    }
    elseif ($item.name) {
        $VAR_RESULTS += $item.name
    }
}

if ($VAR_RESULTS.Count -eq 0) {
    Write-Error "No member names found in fleet members response."
    exit 1
}

Write-Host "Extracted Member Names: $($VAR_RESULTS -join ', ')"

# Query volumes for extracted member names
try {
    $volumesUrl = "$baseUrl/volumes?context_names=$($VAR_RESULTS -join ',')"
    $volumesResponse = Invoke-RestMethod -Uri $volumesUrl -Method Get -Headers $headers -SkipCertificateCheck
    Check-ApiResponse $volumesResponse "volumes"
    Write-Host "Volumes Response:"
    $volumesResponse | ConvertTo-Json -Depth 5
}
catch {
    Write-Error "Volumes request failed: $_"
}

# Query hosts for extracted member names
try {
    $hostsUrl = "$baseUrl/hosts?context_names=$($VAR_RESULTS -join ',')"
    $hostsResponse = Invoke-RestMethod -Uri $hostsUrl -Method Get -Headers $headers -SkipCertificateCheck
    Check-ApiResponse $hostsResponse "hosts"
    Write-Host "Hosts Response:"
    $hostsResponse | ConvertTo-Json -Depth 5
}
catch {
    Write-Error "Hosts request failed: $_"
}
