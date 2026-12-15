# Read-only validation of Windows ACLs. Run on a dedicated, small laboratory tree.
param([Parameter(Mandatory=$true)][string]$Lab)
$ErrorActionPreference = 'Stop'
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$allowed = @($owner, 'S-1-5-18', 'S-1-5-32-544')
function Test-AiGuardPrivatePath([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected link' }
    $acl = $item.GetAccessControl()
    if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $allowed) {
        throw 'Unexpected laboratory owner'
    }
    # OWNER RIGHTS refers to the verified owner (Python 3.13 private directories).
    $principals = $allowed + 'S-1-3-4'
    foreach ($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -eq 'Allow' -and $rule.IdentityReference.Value -notin $principals) {
            throw 'Use a private laboratory with restricted ACLs'
        }
    }
    if ($item.PSIsContainer) {
        foreach ($child in (Get-ChildItem -LiteralPath $Path -Force)) {
            Test-AiGuardPrivatePath $child.FullName
        }
    }
}
Test-AiGuardPrivatePath $Lab
