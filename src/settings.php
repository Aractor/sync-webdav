<?php
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

function respond(int $status, array $body): void
{
    http_response_code($status);
    echo json_encode($body, JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}

$method = $_SERVER['REQUEST_METHOD'];
if ($method === 'GET') {
    $action = 'status';
} elseif ($method === 'POST') {
    $vars = @parse_ini_file('/var/local/emhttp/var.ini', false, INI_SCANNER_RAW) ?: [];
    $expectedToken = $vars['csrf_token'] ?? '';
    $token = $_POST['syncWebDavToken'] ?? $_POST['csrf_token'] ?? null;
    if ($expectedToken === '' || !is_string($token) || !hash_equals($expectedToken, $token)) {
        respond(403, ['error' => 'The Unraid session token expired. Reload the Settings page.']);
    }
    $action = $_POST['action'] ?? '';
} else {
    respond(405, ['error' => 'Use GET for status or POST to change WebDAV settings.']);
}

$command = '/usr/local/sbin/sync-webdav-unraid ';
switch ($action) {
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
        $limit = $_POST['uploadLimit'] ?? null;
        if (!is_string($limit) || !preg_match('/\A[1-9][0-9]{0,4}\z/', $limit) || (int)$limit > 65536) {
            respond(400, ['error' => 'Enter a maximum file size of 1 to 65536 MiB.']);
        }
        $path = $_POST['uploadPath'] ?? null;
        if (!is_string($path) || strlen($path) > 4095 || preg_match('/[\x00-\x1f\x7f]/', $path)) {
            respond(400, ['error' => 'Invalid upload staging directory.']);
        }
        $operation .= ' ' . escapeshellarg($limit) . ' ' . escapeshellarg($path);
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
if ($exitCode !== 0 || count($state) !== 10 || $state[9] !== 'end') {
    respond(503, ['error' => 'Could not read the current WebDAV service status.']);
}
[$updates, $preArray, $autostart, $status, $version, $storage, $uploadLimit, $uploadPath, $activeUploadPath] = $state;
respond(200, [
    'updates' => $updates === '1',
    'preArray' => $preArray === '1',
    'autostart' => $autostart === '1',
    'status' => $status,
    'version' => $version,
    'storage' => $storage,
    'uploadLimit' => $uploadLimit,
    'uploadPath' => $uploadPath,
    'activeUploadPath' => $activeUploadPath,
    'message' => isset($output) && ($_POST['action'] ?? '') === 'save' ? implode("\n", $output) : '',
]);
