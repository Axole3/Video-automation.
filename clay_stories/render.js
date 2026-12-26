// node render.js <story> stills 1.5,4,9   -> build/<story>/stills.jpg
// node render.js <story> video            -> build/<story>/picture.mp4 (silent)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const [, , name, mode, arg] = process.argv, dir = path.join(__dirname, 'build', name), FPS = 30, JOBS = +process.env.JOBS || 4;
const timing = JSON.parse(fs.readFileSync(path.join(dir, 'timing.json')));
async function open(b) {
  const p = await b.newPage(); p.on('pageerror', e => { console.error('PAGE', e.message); process.exitCode = 1; });
  await p.goto('file://' + path.join(__dirname, 'page.html')); await p.evaluate(() => Promise.all([700, 600, 500].map(w => document.fonts.load(w + ' 40px Poppins'))));
  await p.addScriptTag({ path: path.join(__dirname, `story_${name}.js`) }); await p.evaluate(t => setup(t, window.STORY), timing); return p;
}
const shot = async (p, t) => Buffer.from((await p.evaluate(t => frame(t).toDataURL('image/jpeg', .95), t)).slice(23), 'base64');
(async () => {
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  if (mode === 'stills') {
    const ts = arg.split(',').map(Number), pages = await Promise.all(Array.from({ length: Math.min(JOBS, ts.length) }, () => open(b))); fs.rmSync(dir + '/st', { recursive: true, force: true }); fs.mkdirSync(dir + '/st');
    await Promise.all(pages.map(async (p, k) => { for (let i = k; i < ts.length; i += pages.length) fs.writeFileSync(`${dir}/st/${String(i).padStart(3, 0)}.jpg`, await shot(p, ts[i])); }));
    const cols = Math.min(6, ts.length); execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', dir + '/st/%03d.jpg', '-vf', `scale=${process.env.SW || 330}:-1,tile=${cols}x${Math.ceil(ts.length / cols)}`, '-frames:v', '1', dir + '/stills.jpg']);
  } else {
    const n = Math.round(timing.total * FPS), per = Math.ceil(n / JOBS), parts = [];
    await Promise.all(Array.from({ length: JOBS }, async (_, j) => {
      const p = await open(b), out = `${dir}/part${j}.mp4`; parts[j] = out;
      const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', FPS, '-i', '-', '-vf', 'noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-threads', '1', out], { stdio: ['pipe', 'inherit', 'inherit'] });
      for (let f = j * per; f < Math.min(n, (j + 1) * per); f++) { const buf = await shot(p, f / FPS); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
      ff.stdin.end(); await new Promise(r => ff.on('close', r));
    }));
    fs.writeFileSync(dir + '/parts.txt', parts.map(p => `file '${p}'`).join('\n')); execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', dir + '/parts.txt', '-c', 'copy', dir + '/picture.mp4']); parts.forEach(p => fs.unlinkSync(p));
  }
  await b.close();
})();
