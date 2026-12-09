<?php
/*
 * Namela News & Updates: same-site data relay.
 *
 * namela.org's Content Security Policy only lets pages load data from
 * namela.org itself, so the browser cannot read GitHub directly. This file
 * fetches the public news data from GitHub, checks it, keeps the last good
 * copy on the server, and serves it from namela.org.
 *
 * Only these files can be requested: latest.json, archive/index.json and
 * archive/YYYY-MM.json. Nothing else is fetched or stored.
 * Usage: /news/data.php?f=latest.json
 */

const SOURCE = 'https://raw.githubusercontent.com/nameladevelopmentinstitute/namela-news-data/main/data/';
const FRESH_SECONDS = 600;   // re-check GitHub at most every 10 minutes
const MAX_BYTES = 2000000;

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');

$f = isset($_GET['f']) ? (string) $_GET['f'] : 'latest.json';
if (!preg_match('#^(latest\.json|archive/index\.json|archive/\d{4}-\d{2}\.json)$#', $f)) {
    http_response_code(400);
    echo '{"error":"unknown file"}';
    exit;
}

$dir = __DIR__ . '/cache';
if (!is_dir($dir)) {
    @mkdir($dir, 0755, true);
    @file_put_contents($dir . '/.htaccess', "Require all denied\nDeny from all\n");
}
$cache = $dir . '/' . str_replace('/', '_', $f);

function looks_valid($f, $body) {
    $d = json_decode($body, true);
    if (!is_array($d)) return false;
    if ($f === 'latest.json') {
        return isset($d['schema'], $d['updated'], $d['items']) && $d['schema'] === 1 && is_array($d['items']) && count($d['items']) > 0;
    }
    if ($f === 'archive/index.json') return isset($d['months']) && is_array($d['months']);
    return isset($d['month'], $d['items']) && is_array($d['items']);
}

function fetch_remote($url) {
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, array(
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_TIMEOUT => 8,
            CURLOPT_CONNECTTIMEOUT => 5,
            CURLOPT_USERAGENT => 'NamelaNewsRelay/1.0 (+https://namela.org/news/)',
        ));
        $body = curl_exec($ch);
        $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        return ($body !== false && $code === 200) ? $body : null;
    }
    if (ini_get('allow_url_fopen')) {
        $ctx = stream_context_create(array('http' => array('timeout' => 8, 'user_agent' => 'NamelaNewsRelay/1.0')));
        $body = @file_get_contents($url, false, $ctx);
        return $body === false ? null : $body;
    }
    return null;
}

$cached = is_file($cache) ? @file_get_contents($cache) : false;
$age = $cached !== false ? time() - filemtime($cache) : PHP_INT_MAX;

if ($cached !== false && $age < FRESH_SECONDS) {
    header('Cache-Control: public, max-age=300');
    echo $cached;
    exit;
}

$body = fetch_remote(SOURCE . $f);
if ($body !== null && strlen($body) <= MAX_BYTES && looks_valid($f, $body)) {
    @file_put_contents($cache . '.tmp', $body, LOCK_EX);
    @rename($cache . '.tmp', $cache);
    header('Cache-Control: public, max-age=300');
    echo $body;
    exit;
}

if ($cached !== false) {
    // GitHub unreachable or returned bad data: keep serving the last good copy.
    @touch($cache, time() - FRESH_SECONDS + 120); // try GitHub again in about 2 minutes
    header('Cache-Control: public, max-age=120');
    header('X-Namela-News: stale-copy');
    echo $cached;
    exit;
}

http_response_code(503);
header('Cache-Control: no-store');
echo '{"error":"news data unavailable"}';
