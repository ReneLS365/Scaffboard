// The same generated data and lookup run in the UI and the isolated drawing frame.
const catalogIndex=new Map(profile.items.map(item=>[item.id,item]));
function catalogPart(id){return catalogIndex.get(id);}
function legacyName(name){
  return profile.legacyName && String(name||'').toLowerCase().includes(profile.legacyName.toLowerCase());
}
function legacyAnchor(row){
  return (profile.legacyAnchor && row.catalogId===profile.legacyAnchor) || legacyName(row.name);
}
function catalogIssue(row){
  if(row.catalogId==null)return '';
  const item=catalogPart(row.catalogId);
  return !item?'Ukendt del-ID':item.discontinued?'Udgået del':'';
}
function currentChoice(row){
  return row.catalogId!=null && !catalogIssue(row)
    ? {...row,profileRevision:profile.revision} : row;
}
