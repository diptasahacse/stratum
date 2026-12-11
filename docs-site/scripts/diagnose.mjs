// Compiles every MDX page on its own, in a separate Node process, the way Nextra does during a build,
// and writes which page (if any) crashes or runs out of memory. Usage: node scripts/diagnose.mjs
import { spawnSync } from 'node:child_process'
import { readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import os from 'node:os'

if (process.argv[2] === '--one') {
  const { compileMdx } = await import('nextra/compile')
  const { readFileSync } = await import('node:fs')
  const file = process.argv[3]
  const t = Date.now()
  await compileMdx(readFileSync(file, 'utf8'), { filePath: file, mdxOptions: { jsx: true, outputFormat: 'program' } })
  console.log(`ok ${Date.now() - t}ms heap ${Math.round(process.memoryUsage().rss / 1e6)}MB`)
  process.exit(0)
}

const walk = (d) => readdirSync(d).flatMap((n) => {
  const p = join(d, n)
  return statSync(p).isDirectory() ? walk(p) : p.endsWith('.mdx') ? [p] : []
})
const lines = [
  `node ${process.version} ${process.platform} ${process.arch}`,
  `cpus ${os.cpus().length}, total RAM ${Math.round(os.totalmem() / 1e9)} GB, free RAM ${Math.round(os.freemem() / 1e9 * 10) / 10} GB`,
  ''
]
for (const f of walk('content')) {
  const r = spawnSync(process.execPath, ['scripts/diagnose.mjs', '--one', f], { encoding: 'utf8', timeout: 120000 })
  const out = (r.stdout || '').trim().split('\n').pop()
  const err = (r.stderr || '').trim().split('\n').slice(-3).join(' | ')
  const line = `${r.status === 0 ? 'OK  ' : 'FAIL'} ${relative('.', f)}  ${r.status === 0 ? out : `exit=${r.status} signal=${r.signal} ${err}`}`
  console.log(line)
  lines.push(line)
}
writeFileSync('diagnose.log', lines.join('\n') + '\n')
console.log('\nwritten: docs-site/diagnose.log')
