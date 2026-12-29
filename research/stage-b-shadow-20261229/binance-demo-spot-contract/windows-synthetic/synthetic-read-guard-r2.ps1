Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# Pure synthetic guard: no credential API, no network client, no signing.
$script:Alias = 'DF-FR-BINANCE-DEMO-HMAC'
$script:Scope = 'BINANCE_SPOT_DEMO_READ_ONLY'
$script:DemoHost = 'demo-api.binance.com'
$script:Checks=0
$script:ProviderCalls=0
$script:TransportCalls=0
function Check([bool]$Ok) { if(-not $Ok){throw 'SYNTHETIC_CONTROL'}; $script:Checks++ }
function New-Plan([string]$Path) {
    return [ordered]@{
        alias=$script:Alias; scope=$script:Scope; scheme='https'; host=$script:DemoHost;
        port=443; method='GET'; path=$Path; redirect_allowed=$false; retry_count=0;
        authorization='SYNTHETIC_ONLY'; credential_boundary='WINDOWS_PROCESS_ONLY'
    }
}
function Test-Plan($Plan) {
    if($null -eq $Plan -or $Plan -isnot [System.Collections.IDictionary]) {return $false}
    $expected=@('alias','scope','scheme','host','port','method','path','redirect_allowed','retry_count','authorization','credential_boundary')
    if($Plan.Count -ne $expected.Count) {return $false}
    foreach($k in $expected){if(-not $Plan.Contains($k)){return $false}}
    if($Plan.alias -cne $script:Alias -or $Plan.scope -cne $script:Scope -or
       $Plan.scheme -cne 'https' -or $Plan.host -cne $script:DemoHost -or
       $Plan.port -isnot [int] -or $Plan.port -ne 443 -or $Plan.method -cne 'GET' -or
       ($Plan.path -cne '/api/v3/time' -and $Plan.path -cne '/api/v3/account') -or
       $Plan.redirect_allowed -isnot [bool] -or $Plan.redirect_allowed -ne $false -or
       $Plan.retry_count -isnot [int] -or $Plan.retry_count -ne 0 -or
       $Plan.authorization -cne 'SYNTHETIC_ONLY' -or $Plan.credential_boundary -cne 'WINDOWS_PROCESS_ONLY'){return $false}
    return $true
}
function Invoke-SyntheticRead($Plan,[string]$Fault='NONE') {
    if(-not (Test-Plan $Plan)){return [ordered]@{status='HOLD_SCOPE';credential_values_output=0;network_requests=0;real_orders=0}}
    try {
        if($Plan.path -ceq '/api/v3/account') {
            # Mock opaque handle only. No actual vault or secret access exists.
            $script:ProviderCalls++
            $opaqueHandle = [object]::new()
            if($Fault -ceq 'PROVIDER'){throw 'SYNTHETIC_PRIVATE_SENTINEL'}
        }
        $script:TransportCalls++
        if($Fault -ceq 'TRANSPORT'){throw 'SYNTHETIC_PRIVATE_SENTINEL'}
        if($Fault -ceq 'REDIRECT'){return [ordered]@{status='HOLD_REMOTE_TRANSPORT';credential_values_output=0;network_requests=0;real_orders=0}}
        $receipt=[ordered]@{scheme='https';host=$script:DemoHost;method='GET';path=$Plan.path;http_status=200;redirect_count=0;tls_verified=$true;scope=$script:Scope}
        if($Plan.path -ceq '/api/v3/time') {$body=[ordered]@{serverTime=123456789}}
        else {$body=[ordered]@{accountType='SPOT';uid=123;permissions=@('SPOT');canTrade=$false;canDeposit=$false;canWithdraw=$false;updateTime=123456789;balances=@([ordered]@{asset='SYNTH';free='1.25';locked='0'})}}
        # Fabricated values only for existing pure contract tests.
        return [ordered]@{status='SYNTHETIC_RECEIPT_ONLY';transport=$receipt;body=$body;credential_values_output=0;network_requests=0;real_orders=0}
    } catch {
        return [ordered]@{status='HOLD_LOCAL_OR_TRANSPORT';credential_values_output=0;network_requests=0;real_orders=0}
    }
}
function Main {
    $ok=Invoke-SyntheticRead (New-Plan '/api/v3/time')
    Check ($ok.status -ceq 'SYNTHETIC_RECEIPT_ONLY' -and $script:ProviderCalls -eq 0)
    $account=Invoke-SyntheticRead (New-Plan '/api/v3/account')
    Check ($account.status -ceq 'SYNTHETIC_RECEIPT_ONLY' -and $script:ProviderCalls -eq 1)
    Check ($account.transport.Count -eq 8 -and $account.transport.scope -ceq $script:Scope)
    $beforeProvider=$script:ProviderCalls; $beforeTransport=$script:TransportCalls
    foreach($pair in @(
        @('alias','DF-FR-BINANCE-PRODUCTION-HMAC'),@('scope','PRODUCTION'),@('host','api.binance.com'),
        @('host','testnet.binance.vision'),@('host','demo-api.binance.com.evil.invalid'),@('scheme','http'),
        @('port',80),@('method','POST'),@('path','/api/v3/order'),@('path','/api/v3/account?anything=1'),
        @('path','/api/v3/account/'),@('redirect_allowed',$true),@('retry_count',1),
        @('authorization','NONE'),@('credential_boundary','WSL_PIPE')
    )){
        $q=New-Plan '/api/v3/account';$q[$pair[0]]=$pair[1]
        Check ((Invoke-SyntheticRead $q).status -ceq 'HOLD_SCOPE')
    }
    $q=New-Plan '/api/v3/account';$q['unexpected_value']='SYNTHETIC_PRIVATE_SENTINEL'
    Check ((Invoke-SyntheticRead $q).status -ceq 'HOLD_SCOPE')
    Check ($script:ProviderCalls -eq $beforeProvider -and $script:TransportCalls -eq $beforeTransport)
    foreach($f in @('PROVIDER','TRANSPORT','REDIRECT')){
        $q=Invoke-SyntheticRead (New-Plan '/api/v3/account') $f
        Check ($q.status.StartsWith('HOLD_') -and $q.credential_values_output -eq 0 -and $q.network_requests -eq 0)
        Check (-not (($q|ConvertTo-Json -Compress).Contains('SYNTHETIC_PRIVATE_SENTINEL')))
    }
    $out=[ordered]@{status='PASS_WINDOWS_PURE_SYNTHETIC_DEMO_READ_GUARD_ONLY';checks=$script:Checks;actual_credential_reads=0;vault_entries_enumerated=0;network_requests=0;account_calls=0;actual_signatures=0;real_orders=0;credentials_output=0;route_scope=$script:Scope;windows_process=$true;real_client_installed=$false;real_credential_provider_implemented=$false}
    # Only fabricated test receipts are persisted for pure normalizer tests.
    $p=Join-Path $PSScriptRoot 'synthetic-fixtures.json'
    if(Test-Path -LiteralPath $p){throw 'NO_OVERWRITE'}
    [ordered]@{time=$ok;account=$account}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $p -Encoding utf8
    $p=Join-Path $PSScriptRoot 'technical.json'
    if(Test-Path -LiteralPath $p){throw 'NO_OVERWRITE'}
    $out|ConvertTo-Json -Compress|Set-Content -LiteralPath $p -Encoding utf8
    $out|ConvertTo-Json -Compress
}
try { Main } catch { Write-Output '{"status":"HOLD_SYNTHETIC_GUARD","credentials_output":0,"network_requests":0,"real_orders":0}'; exit 1 }
