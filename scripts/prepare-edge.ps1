# Run once from the repository root in an interactive Windows PowerShell session.
$ErrorActionPreference = 'Stop'
$lab = Join-Path $env:LOCALAPPDATA 'AI-Guard\Edge-v010'
$certs = Join-Path $lab 'certs'
$key = Join-Path $certs 'edge-key.pem'
$cert = Join-Path $certs 'edge-cert.pem'
$python = '.\.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath 'edge\__main__.py')) { throw 'Start in the AI-Guard repository root.' }
if (Test-Path -LiteralPath $lab) { throw 'Lab already exists. Follow README for an existing lab.' }
$openssl = (Get-Command openssl.exe -CommandType Application | Select-Object -First 1).Source
& $python -c "import fastapi, uvicorn, argon2, jinja2"
if ($LASTEXITCODE -ne 0) { throw 'Install requirements first.' }
New-Item -ItemType Directory -Path $lab -ErrorAction Stop | Out-Null
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User
$allowed = @($owner.Value, 'S-1-5-18', 'S-1-5-32-544')
$acl = Get-Acl -LiteralPath $lab
$acl.SetAccessRuleProtection($true, $false)
foreach ($id in $allowed) {
    $sid = [Security.Principal.SecurityIdentifier]::new($id)
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        $sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow'))
}
Set-Acl -LiteralPath $lab -AclObject $acl
$effective = Get-Acl -LiteralPath $lab
$rules = $effective.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])
if (!$effective.AreAccessRulesProtected -or ($rules | Where-Object {
    $_.AccessControlType -eq 'Allow' -and $_.IdentityReference.Value -notin $allowed
})) { throw 'Lab permissions could not be verified. No key created.' }
New-Item -ItemType Directory -Path $certs | Out-Null
& $openssl req -x509 -newkey rsa:3072 -nodes -days 7 -keyout $key -out $cert `
    -subj '/CN=localhost' -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost' `
    -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth'
if ($LASTEXITCODE -ne 0) { throw 'Certificate generation failed.' }
& $openssl verify -CAfile $cert -verify_ip 127.0.0.1 $cert
if ($LASTEXITCODE -ne 0) { throw 'Certificate verification failed.' }
& $openssl x509 -in $cert -noout -dates -fingerprint -sha256
Write-Output "Lab prepared at $lab"
