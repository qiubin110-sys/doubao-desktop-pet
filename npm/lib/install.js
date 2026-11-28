'use strict';
/* 豆包桌宠 npm 安装器：从 GitHub Releases 拉 zip，解到本地目录，注册命令 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const https = require('https');
const { execFileSync, spawn } = require('child_process');

const REPO = 'qiubin110-sys/doubao-desktop-pet';
const APP_DIR = path.join(process.env.LOCALAPPDATA || os.homedir(), 'Programs', 'DoubaoPet');
const EXE = 'DoubaoPet.exe';

function api(url) {
  return new Promise((resolve, reject) => {
    https.get(url, {
      headers: { 'User-Agent': 'doubao-pet-cli', Accept: 'application/vnd.github+json' }
    }, (res) => {
      let buf = '';
      res.on('data', (d) => (buf += d));
      res.on('end', () => {
        if (res.statusCode >= 300) return reject(new Error(`HTTP ${res.statusCode}: ${buf.slice(0, 120)}`));
        try { resolve(JSON.parse(buf)); } catch (e) { reject(e); }
      });
    }).on('error', reject);
  });
}

function download(url, dest) {
  return new Promise((resolve, reject) => {
    const file = fs.createWriteStream(dest);
    const go = (u) => https.get(u, { headers: { 'User-Agent': 'doubao-pet-cli' } }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) return go(res.headers.location);
      if (res.statusCode >= 300) return reject(new Error(`HTTP ${res.statusCode}`));
      res.pipe(file);
      file.on('finish', () => file.close(() => resolve(dest)));
    }).on('error', reject);
    go(url);
  });
}

async function fetchRelease(version) {
  const url = version
    ? `https://api.github.com/repos/${REPO}/releases/tags/v${version}`
    : `https://api.github.com/repos/${REPO}/releases/latest`;
  const data = await api(url);
  const assets = data.assets || [];
  const zip = assets.find((a) => a.name.endsWith('.zip'));
  if (!zip) throw new Error('这个版本没有 zip 资源');
  return { version: String(data.tag_name).replace(/^v/, ''), zip: zip.browser_download_url, page: data.html_url };
}

async function install(version) {
  const rel = await fetchRelease(version);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'doubao-pet-'));
  const zfile = path.join(tmp, 'pet.zip');
  console.log(`下载 v${rel.version} …`);
  await download(rel.zip, zfile);
  fs.rmSync(APP_DIR, { recursive: true, force: true });
  fs.mkdirSync(APP_DIR, { recursive: true });
  // Windows 自带的 bsdtar 能解 zip，省掉依赖
  execFileSync('tar', ['-xf', zfile, '-C', APP_DIR], { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true, force: true });
  const exe = path.join(APP_DIR, EXE);
  if (!fs.existsSync(exe)) throw new Error('解压后没找到 DoubaoPet.exe');
  console.log(`已装到 ${APP_DIR}`);
  console.log('启动：doubao-pet start');
  return exe;
}

function runningPids() {
  try {
    const out = execFileSync('tasklist', ['/fi', 'imagename eq ' + EXE, '/fo', 'csv', '/nh'], { encoding: 'utf8' });
    return out.split('\n').filter((l) => l.includes(EXE)).length;
  } catch (e) { return 0; }
}

module.exports = { install, runningPids, APP_DIR, EXE, fetchRelease, download };
