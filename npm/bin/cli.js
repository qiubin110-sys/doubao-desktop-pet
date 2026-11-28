#!/usr/bin/env node
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn, execFileSync } = require('child_process');
const { install, APP_DIR, EXE } = require('../lib/install');

const exe = path.join(APP_DIR, EXE);
const args = process.argv.slice(2);
const cmd = args[0] || 'start';

function ensure() {
  if (!fs.existsSync(exe)) {
    console.error('还没安装，先跑一下：doubao-pet install');
    process.exit(1);
  }
}

function uninstall() {
  const uninst = path.join(APP_DIR, 'Uninstall.exe');
  if (fs.existsSync(uninst)) {
    execFileSync(uninst, ['/uninstall'], { stdio: 'inherit' });
  } else {
    try { execFileSync('taskkill', ['/f', '/im', EXE], { stdio: 'ignore' }); } catch (e) {}
  }
  fs.rmSync(APP_DIR, { recursive: true, force: true });
  fs.rmSync(path.join(process.env.APPDATA || '', 'DoubaoPet'), { recursive: true, force: true });
  console.log('已卸载（自启项与配置也清掉了）');
}

(async () => {
  switch (cmd) {
    case 'install':
    case 'i':
      await install(args[1]);
      break;
    case 'start':
    case 'open':
      ensure();
      spawn(exe, [], { detached: true, stdio: 'ignore', cwd: APP_DIR }).unref();
      console.log('她出来啦～');
      break;
    case 'update':
    case 'upgrade':
      await install();
      break;
    case 'uninstall':
    case 'remove':
      uninstall();
      break;
    case 'path':
      console.log(APP_DIR);
      break;
    default:
      console.log('用法：doubao-pet [install|start|update|uninstall|path]');
  }
})().catch((e) => {
  console.error('出错了：', e.message);
  process.exit(1);
});
