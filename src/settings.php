<?php
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

function respond(int $status, array $body): void
{
    http_response_code($status);
    echo json_encode($body, JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    respond(405, ['error' => 'Use POST to query or change WebDAV settings.']);
}

$vars = @parse_ini_file('/var/local/emhttp/var.ini', false, INI_SCANNER_RAW) ?: [];
$expectedToken = $vars['csrf_token'] ?? '';
$token = $_POST['csrf_token'] ?? null;
if ($expectedToken === '' || !is_string($token) || !hash_equals($expectedToken, $token)) {
    respond(403, ['error' => 'The Unraid session token expired. Reload the Settings page.']);
}

$command = '/usr/local/sbin/sync-webdav-unraid ';
switch ($_POST['action'] ?? '') {
    case 'status':
        $operation = 'show-settings';
        break;
    case 'start':
        $operation = 'start';
        break;
    case 'stop':
        $operation = 'stop';
        break;
    case 'save':
        $operation = 'save-settings';
        foreach (['updates', 'preArray', 'autostart', 'confirmed'] as $key) {
            $value = $_POST[$key] ?? null;
            if ($value !== '0' && $value !== '1') {
                respond(400, ['error' => 'Invalid WebDAV setting.']);
            }
            $operation .= ' ' . escapeshellarg($value);
        }
        break;
    default:
        respond(400, ['error' => 'Unknown WebDAV action.']);
}

if ($operation !== 'show-settings') {
    exec($command . $operation . ' 2>&1', $output, $exitCode);
    if ($exitCode !== 0) {
        respond(409, ['error' => implode("\n", $output) ?: 'The WebDAV action failed.']);
    }
}

exec($command . 'show-settings 2>&1', $state, $exitCode);
if ($exitCode !== 0 || count($state) !== 6) {
    respond(503, ['error' => 'Could not read the current WebDAV service status.']);
}
[$updates, $preArray, $autostart, $status, $version, $storage] = $state;
respond(200, [
    'updates' => $updates === '1',
    'preArray' => $preArray === '1',
    'autostart' => $autostart === '1',
    'status' => $status,
    'version' => $version,
    'storage' => $storage,
]);
