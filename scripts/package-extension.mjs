import {readFileSync,readdirSync,lstatSync,mkdirSync,writeFileSync,openSync,writeSync,closeSync,cpSync,rmSync,mkdtempSync,renameSync} from 'node:fs';
import {resolve,dirname,extname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {deflateRawSync} from 'node:zlib';
const textExtensions=new Set(['.py','.js','.mjs','.ts','.tsx','.css','.json','.md','.txt','.html','.toml','.yaml','.svg','.ini']);
export function filesIn(folder,prefix=''){
  return readdirSync(folder).sort().flatMap(name=>{
    const path=resolve(folder,name),rel=prefix?`${prefix}/${name}`:name,stat=lstatSync(path);
    if(stat.isSymbolicLink())throw new Error(`Symlink refused: ${rel}`);
    if(stat.isDirectory())return filesIn(path,rel);
    if(!stat.isFile())throw new Error(`Invalid release file: ${rel}`);
    return [{path:rel,source:path}];
  });
}
const table=Uint32Array.from({length:256},(_,value)=>{let c=value;for(let i=0;i<8;i++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0;});
export function crc32(bytes){let c=0xffffffff;for(const byte of bytes)c=table[(c^byte)&255]^(c>>>8);return(c^0xffffffff)>>>0;}
function safe(name){if(!name||name.startsWith('/')||name.includes('\\')||name.includes(':')||name.split('/').some(part=>!part||part==='.'||part==='..'))throw new Error(`Unsafe ZIP path ${name}`);}
export function zipEntries(entries,output){
  mkdirSync(dirname(output),{recursive:true});
  const temporary=mkdtempSync(resolve(dirname(output),'.zip-'));
  const pending=resolve(temporary,'archive.zip');
  try {
    const fd=openSync(pending,'wx');const central=[];const seen=new Set();let offset=0;
    try {
    for(const item of [...entries].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0)){
      safe(item.path);if(seen.has(item.path))throw new Error(`Duplicate ZIP path ${item.path}`);seen.add(item.path);
      const name=Buffer.from(item.path,'utf8');let bytes=readFileSync(item.source);if(bytes.length>64*1024*1024)throw new Error(`Oversized release entry ${item.path}`);
      if(textExtensions.has(extname(item.path))&&!item.path.startsWith('assets/')&&!item.path.startsWith('veratag_django_cms/static/veratag_django_cms/icons/')&&!item.path.startsWith('veratag_django_cms/static/veratag_django_cms/marks/'))bytes=Buffer.from(bytes.toString('utf8').replace(/\r\n?/g,'\n'));
      const compressed=deflateRawSync(bytes,{level:9});const crc=crc32(bytes);
      if(name.length>65535||offset>0xffffffff||seen.size>65535)throw new Error('ZIP64 unsupported');
      const local=Buffer.alloc(30);local.writeUInt32LE(0x04034b50);local.writeUInt16LE(20,4);local.writeUInt16LE(0x800,6);local.writeUInt16LE(8,8);local.writeUInt16LE(0x5021,12);local.writeUInt32LE(crc,14);local.writeUInt32LE(compressed.length,18);local.writeUInt32LE(bytes.length,22);local.writeUInt16LE(name.length,26);
      const record=Buffer.alloc(46);record.writeUInt32LE(0x02014b50);record.writeUInt16LE(20,4);record.writeUInt16LE(20,6);record.writeUInt16LE(0x800,8);record.writeUInt16LE(8,10);record.writeUInt16LE(0x5021,14);record.writeUInt32LE(crc,16);record.writeUInt32LE(compressed.length,20);record.writeUInt32LE(bytes.length,24);record.writeUInt16LE(name.length,28);record.writeUInt32LE(offset,42);
      for(const data of [local,name,compressed])writeSync(fd,data);offset+=local.length+name.length+compressed.length;central.push(record,name);
    }
    const size=central.reduce((sum,entry)=>sum+entry.length,0);if(size+offset>0xffffffff)throw new Error('ZIP64 unsupported');
    for(const data of central)writeSync(fd,data);
    const end=Buffer.alloc(22);end.writeUInt32LE(0x06054b50);end.writeUInt16LE(seen.size,8);end.writeUInt16LE(seen.size,10);end.writeUInt32LE(size,12);end.writeUInt32LE(offset,16);writeSync(fd,end);
    }finally{closeSync(fd);}
    renameSync(pending,output);
  }finally{rmSync(temporary,{recursive:true,force:true});}
  return output;
}
export function centralDirectory(path){
  const bytes=readFileSync(path),end=bytes.length-22;if(end<0||bytes.readUInt32LE(end)!==0x06054b50)throw new Error('Invalid ZIP end record');
  const count=bytes.readUInt16LE(end+10);let offset=bytes.readUInt32LE(end+16);const entries=new Map();
  for(let i=0;i<count;i++){if(bytes.readUInt32LE(offset)!==0x02014b50)throw new Error('Invalid central directory');const len=bytes.readUInt16LE(offset+28),extra=bytes.readUInt16LE(offset+30),comment=bytes.readUInt16LE(offset+32);const name=bytes.toString('utf8',offset+46,offset+46+len);safe(name);if(entries.has(name))throw new Error(`Duplicate entry ${name}`);entries.set(name,bytes.readUInt32LE(offset+16));offset+=46+len+extra+comment;}
  if(offset!==end)throw new Error('Invalid central directory length');return entries;
}

export function syncAdminAssets(root) {
  const source = resolve(root, 'assets/admin');
  const target = resolve(root, 'veratag_django_cms/static/veratag_django_cms/admin');
  const assets = filesIn(source);
  for (const name of ['veratag-admin-ui.js', 'veratag-admin-ui.css']) {
    const asset = assets.find(item => item.path === name);
    if (!asset || lstatSync(asset.source).size === 0) throw new Error(`Missing or empty admin asset: ${name}`);
  }
  // The standalone HTML is a build input; Django renders its own shell.
  rmSync(target, { recursive: true, force: true });
  for (const item of assets) {
    if (item.path === 'index.html' || item.path.endsWith('.map')) continue;
    const output = resolve(target, item.path);
    mkdirSync(dirname(output), { recursive: true });
    cpSync(item.source, output);
  }
  console.log('Compiled admin JavaScript and CSS installed in Django static directory');
}

export function runtimeEntries(root) {
  const entries = filesIn(resolve(root, 'veratag_django_cms'), 'veratag_django_cms')
    .filter(item => !item.path.split('/').includes('__pycache__') && !item.path.endsWith('.pyc') && !item.path.endsWith('.map'));
  for (const name of ['pyproject.toml','PYPI.md','README.md','LICENSE','TRADEMARKS.md','THIRD_PARTY_NOTICES.txt']) {
    entries.push({path: name, source: resolve(root, name)});
  }
  return entries;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.length !== 3 || process.argv[2] !== '--sync-admin-assets') throw new Error('Expected --sync-admin-assets');
  syncAdminAssets(process.cwd());
}
