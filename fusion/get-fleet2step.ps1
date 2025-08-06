$AuthAction = @{
    password = ${pureuser}
    username = ${jjones}
}

$ApiToken = Invoke-RestMethod -Method Post -Uri "https://10.21.204.131/api/2.45/auth/apitoken" -Body $AuthAction -SkipCertificateCheck -Verbose

$SessionAction = @{
    api_token = $ApiToken.api_token
}

Invoke-RestMethod -Method Post -Uri "https://10.21.204.131/api/2.45/auth/session" -Body $SessionAction -SessionVariable Session -SkipCertificateCheck -Verbose

Invoke-RestMethod -Method Get -Uri "https://10.21.204.131/api/2.45/volume" -WebSession $Session -SkipCertificateCheck -Verbose


function Get-FetchParseFleets {
    # GET request to retrieve the fleet name
    $responseFleet = Invoke-RestMethod -Uri "https://10.21.204.131/api/2.45/fleets" -Method Get -WebSession $Session -SkipCertificateCheck -Verbose
    $fleetName = $responseFleet.items[0].name

    # GET request to retrieve arrays within the fleet
    $responseFleetMembers = Invoke-RestMethod -Uri "https://10.21.204.131/api/2.45/fleets/members?fleet_names=$fleetName" -Method Get -WebSession $Session -SkipCertificateCheck -Verbose

    # Store the results in a variable
    $fleetMembersData = $responseFleetMembers

    # Extract "name" values from the JSON response
    $fleetMemberNames = $fleetMembersData.items | Where-Object { $_.name } | ForEach-Object { $_.name }

    # Perform another GET request using the extracted "name" values
    $responseVolumes = Invoke-RestMethod -Uri "https://10.21.204.131/api/2.45/volumes?context_names=$(($fleetMemberNames -join ','))" -Method Get -WebSession $Session -SkipCertificateCheck -Verbose
    $responseVolumes | ConvertTo-Json | Write-Output
}

# Call the function
Get-FetchParseFleets