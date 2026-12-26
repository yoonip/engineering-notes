//! Offline validation-evidence audit. Integrity, not authentication.
//! Assumes an immutable local snapshot during verification (not hostile concurrent FS updates).
use serde::{Deserialize,Serialize};
use sha2::{Digest,Sha256};
use std::{collections::{BTreeMap,BTreeSet},fs::{self,File},io::Read,path::{Component,Path}};

pub const MAX_MANIFEST:u64=1024*1024;
pub const MAX_EVIDENCE:u64=16*1024*1024;
pub const MAX_TOTAL_EVIDENCE:u64=64*1024*1024;
const MAX_TESTS:usize=4096;

#[derive(Debug,Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plan{pub schema:u32,pub run_id:String,pub required:Vec<String>}
#[derive(Debug,Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Results{pub schema:u32,pub run_id:String,pub cases:Vec<Case>}
#[derive(Debug,Clone,Copy,PartialEq,Eq,Deserialize,Serialize)]
#[serde(rename_all="SCREAMING_SNAKE_CASE")]
pub enum CaseStatus{Pass,Fail,Skip,Error}
#[derive(Debug,Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Case{pub id:String,pub status:CaseStatus,pub evidence:Option<Evidence>}
#[derive(Debug,Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Evidence{pub path:String,pub bytes:u64,pub sha256:String}
#[derive(Debug,Clone,Copy,PartialEq,Eq,Serialize)]
#[serde(rename_all="SCREAMING_SNAKE_CASE")]
pub enum Overall{Pass,Fail,Incomplete}
#[derive(Debug,PartialEq,Eq,Serialize)]
pub struct CaseReport{pub id:String,pub status:Option<CaseStatus>,pub evidence_verified:bool}
#[derive(Debug,PartialEq,Eq,Serialize)]
pub struct Report{pub schema:u32,pub run_id:String,pub status:Overall,pub required:usize,
    pub passed:usize,pub failed:usize,pub skipped:usize,pub errors:usize,pub missing:usize,
    pub cases:Vec<CaseReport>}
#[derive(Debug,PartialEq,Eq)]
pub enum AuditError{
    Schema,RunId,EmptyPlan,TooManyTests,InvalidId,DuplicatePlanId(String),DuplicateResultId(String),
    UnexpectedId(String),MissingEvidence(String),UnexpectedEvidence(String),
    InvalidPath(String),ReusedPath(String),InvalidHash(String),EvidenceLimit(String),TotalEvidenceLimit,
    FileAccess(String),NotRegular(String),SizeMismatch(String),DigestMismatch(String),Manifest(String),
}

fn valid_id(s:&str)->bool{
    !s.is_empty()&&s.len()<=80&&s.bytes().all(|b|b.is_ascii_alphanumeric()||matches!(b,b'_'|b'-'|b'.'))
}
fn valid_digest(s:&str)->bool{s.len()==64&&s.bytes().all(|b|b.is_ascii_digit()||(b'a'..=b'f').contains(&b))}
pub fn read_manifest<T:serde::de::DeserializeOwned>(p:&Path)->Result<T,AuditError>{
    let file=File::open(p).map_err(|_|AuditError::Manifest("cannot open manifest".into()))?;
    let mut data=Vec::new();
    file.take(MAX_MANIFEST+1).read_to_end(&mut data).map_err(|_|AuditError::Manifest("cannot read manifest".into()))?;
    if data.len() as u64>MAX_MANIFEST{return Err(AuditError::Manifest("manifest too large".into()));}
    serde_json::from_slice(&data).map_err(|e|AuditError::Manifest(e.to_string()))
}

/// Only portable normal path components are permitted. Reject symlinks rather
/// than resolving them. This check is not an openat2-style race-proof sandbox.
fn evidence_path(root:&Path,s:&str)->Result<std::path::PathBuf,AuditError>{
    if s.is_empty()||s.len()>512||s.contains('\\')||s.contains(':')
        ||s.split('/').any(|p|p.is_empty()||p=="."||p==".."||!valid_id(p)){
        return Err(AuditError::InvalidPath(s.into()));
    }
    let mut p=root.to_path_buf();
    for part in Path::new(s).components(){
        let Component::Normal(name)=part else{return Err(AuditError::InvalidPath(s.into()));};
        p.push(name);
        let m=fs::symlink_metadata(&p).map_err(|_|AuditError::FileAccess(s.into()))?;
        if m.file_type().is_symlink(){return Err(AuditError::InvalidPath(s.into()));}
    }
    if !fs::metadata(&p).map_err(|_|AuditError::FileAccess(s.into()))?.is_file(){
        return Err(AuditError::NotRegular(s.into()));
    }
    Ok(p)
}

fn verify_file(root:&Path,e:&Evidence)->Result<(),AuditError>{
    if !valid_digest(&e.sha256){return Err(AuditError::InvalidHash(e.path.clone()));}
    if e.bytes==0||e.bytes>MAX_EVIDENCE{return Err(AuditError::EvidenceLimit(e.path.clone()));}
    let path=evidence_path(root,&e.path)?;
    let file=File::open(path).map_err(|_|AuditError::FileAccess(e.path.clone()))?;
    if file.metadata().map_err(|_|AuditError::FileAccess(e.path.clone()))?.len()!=e.bytes{
        return Err(AuditError::SizeMismatch(e.path.clone()));
    }
    let mut h=Sha256::new();
    let mut remaining=file.take(e.bytes+1);
    let mut buf=[0_u8;8192];
    let mut count=0_u64;
    loop{
        let n=remaining.read(&mut buf).map_err(|_|AuditError::FileAccess(e.path.clone()))?;
        if n==0{break;}
        h.update(&buf[..n]);count+=n as u64;
    }
    if count!=e.bytes{return Err(AuditError::SizeMismatch(e.path.clone()));}
    if format!("{:x}",h.finalize())!=e.sha256{return Err(AuditError::DigestMismatch(e.path.clone()));}
    Ok(())
}

pub fn audit(plan:&Plan,results:&Results,root:&Path)->Result<Report,AuditError>{
    if plan.schema!=1||results.schema!=1{return Err(AuditError::Schema);}
    if !valid_id(&plan.run_id)||plan.run_id!=results.run_id{return Err(AuditError::RunId);}
    if plan.required.is_empty(){return Err(AuditError::EmptyPlan);}
    if plan.required.len()>MAX_TESTS||results.cases.len()>MAX_TESTS{return Err(AuditError::TooManyTests);}
    let root_meta=fs::symlink_metadata(root).map_err(|_|AuditError::FileAccess("evidence root".into()))?;
    if !root_meta.is_dir()||root_meta.file_type().is_symlink(){return Err(AuditError::InvalidPath("evidence root".into()));}
    let mut required=BTreeSet::new();
    for id in &plan.required{
        if !valid_id(id){return Err(AuditError::InvalidId);}
        if !required.insert(id.as_str()){return Err(AuditError::DuplicatePlanId(id.clone()));}
    }
    let mut by_id=BTreeMap::new();
    for c in &results.cases{
        if !valid_id(&c.id){return Err(AuditError::InvalidId);}
        if !required.contains(c.id.as_str()){return Err(AuditError::UnexpectedId(c.id.clone()));}
        if by_id.insert(c.id.as_str(),c).is_some(){return Err(AuditError::DuplicateResultId(c.id.clone()));}
    }
    let mut seen_paths=BTreeSet::new();
    let mut total=0_u64;
    let(mut passed,mut failed,mut skipped,mut errors,mut missing)=(0,0,0,0,0);
    let mut rows=Vec::new();
    // Output order follows the signed-off plan, not the order in which results arrived.
    for id in &plan.required{
        let Some(c)=by_id.get(id.as_str()) else{
            missing+=1;rows.push(CaseReport{id:id.clone(),status:None,evidence_verified:false});continue;
        };
        let verified=if c.status==CaseStatus::Skip{
            if c.evidence.is_some(){return Err(AuditError::UnexpectedEvidence(id.clone()));}
            false
        }else{
            let e=c.evidence.as_ref().ok_or_else(||AuditError::MissingEvidence(id.clone()))?;
            if !seen_paths.insert(e.path.as_str()){return Err(AuditError::ReusedPath(e.path.clone()));}
            total=total.checked_add(e.bytes).ok_or(AuditError::TotalEvidenceLimit)?;
            if total>MAX_TOTAL_EVIDENCE{return Err(AuditError::TotalEvidenceLimit);}
            verify_file(root,e)?;true
        };
        match c.status{CaseStatus::Pass=>passed+=1,CaseStatus::Fail=>failed+=1,
            CaseStatus::Skip=>skipped+=1,CaseStatus::Error=>errors+=1}
        rows.push(CaseReport{id:id.clone(),status:Some(c.status),evidence_verified:verified});
    }
    let status=if failed!=0{Overall::Fail}else if skipped+errors+missing!=0{Overall::Incomplete}else{Overall::Pass};
    Ok(Report{schema:1,run_id:plan.run_id.clone(),status,required:plan.required.len(),
        passed,failed,skipped,errors,missing,cases:rows})
}
