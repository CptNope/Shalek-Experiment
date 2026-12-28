// Reads the small files made by tools/shrink.py. Each list of numbers is stored as steps from
// one point to the next, low bytes first and high bytes after, which compresses far better
// than the plain numbers. What comes out is in the original layout.
const kinds={u16:Uint16Array,i8:Int8Array,u8:Uint8Array,u32:Uint32Array}

// Points of one shape: `parts` numbers each, kept to 16-`shift` bits.
export function points(bytes,at,count,parts,kind,shift){
 const out=new kinds[kind](count*parts),wide=kind==='u16',n=count*parts,mask=kind==='u16'?65535:255
 for(let c=0;c<parts;c++){
  let v=0
  for(let i=0;i<count;i++){
   const j=c*count+i,z=bytes[at+j]|(wide?bytes[at+n+j]<<8:0)
   v=(v+(z&1?-(z+1>>1):z>>1))&mask
   out[i*parts+c]=v<<shift
  }
 }
 return out
}
// Triangles name their corners by how far back from the newest point they are.
export function corners(bytes,at,count,wide){
 const out=new (wide?Uint32Array:Uint16Array)(count);let next=0
 for(let i=0;i<count;i++){const back=bytes[at+i]|bytes[at+count+i]<<8|(wide?bytes[at+2*count+i]<<16:0);out[i]=next-back;if(!back)next++}
 return out
}
// Small files are compressed as a whole and begin with the word TINY. Others pass through.
export async function inflate(buffer){
 if(buffer.byteLength<4||new DataView(buffer).getUint32(0)!==0x54494e59)return buffer
 if(!globalThis.DecompressionStream)throw new DOMException('This browser cannot unpack small files.','EncodingError')
 return new Response(new Blob([new Uint8Array(buffer,4)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()
}
// Returns null for a file in the plain layout.
export function openSmall(buffer){
 const size=new DataView(buffer).getUint32(0,true),head=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size)))
 if(!head.small)return null
 const bytes=new Uint8Array(buffer,4+size),lists=head.small.map(([how,at,n,parts,kind,shift])=>{
  if(how==='points')return points(bytes,at,n,parts,kind,shift)
  if(how==='corners')return corners(bytes,at,n,kind==='u32')
  return kind==='u8'?bytes.subarray(at,at+n):new kinds[kind](bytes.slice(at,at+n*kinds[kind].BYTES_PER_ELEMENT).buffer)
 })
 return {head:head.head,lists}
}
// The picture type is written in the file's first bytes.
export const pictureType=b=>b[4]===0x66&&b[5]===0x74?'image/avif':'image/webp'
// The scenery built into the page: numbers as base64, or as the steps written by tools/tighten.cjs.
export function numbers(s,Kind){
 if(typeof s==='string')return new Kind(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer)
 const [back,split,n,low,high]=s,out=new Uint16Array(n);let j=0
 if(!back){let next=0;for(let k=0;k<n;k++){const d=low.charCodeAt(k)-35|high.charCodeAt(k)-35<<8;out[k]=next-d;if(!d)next++}return out} // corners, counted back from the newest point
 for(let c=0;c<split;c++)for(let k=c;k<n;k+=split){const z=low.charCodeAt(j)-35|high.charCodeAt(j++)-35<<8;out[k]=z&1?-(z+1>>1):z>>1}
 for(let k=back;k<n;k++)out[k]+=out[k-back]
 return Kind===Uint16Array?out:Kind.from(out)
}
