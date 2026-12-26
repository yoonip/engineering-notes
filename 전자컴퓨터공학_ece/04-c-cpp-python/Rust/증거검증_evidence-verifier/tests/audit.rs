use rust_evidence_verifier::*;
use sha2::{Digest,Sha256};
use std::{fs,path::PathBuf,sync::atomic::{AtomicUsize,Ordering}};
static NEXT:AtomicUsize=AtomicUsize::new(0);
struct Temp(PathBuf);
impl Temp{
    fn new()->Self{let p=std::env::temp_dir().join(format!("evidence-lab-{}-{}",std::process::id(),NEXT.fetch_add(1,Ordering::Relaxed)));fs::create_dir(&p).unwrap();Self(p)}
    fn case(&self,id:&str,status:CaseStatus)->Case{
        let path=format!("{id}.log");let bytes=format!("case {id}\nstatus {status:?}\n");
        fs::write(self.0.join(&path),bytes.as_bytes()).unwrap();
        Case{id:id.into(),status,evidence:Some(Evidence{path,bytes:bytes.len() as u64,sha256:format!("{:x}",Sha256::digest(bytes.as_bytes()))})}
    }
}
impl Drop for Temp{fn drop(&mut self){let _=fs::remove_dir_all(&self.0);}}
fn plan()->Plan{Plan{schema:1,run_id:"run-01".into(),required:vec!["BOOT".into(),"DMA".into()]}}
fn results(cases:Vec<Case>)->Results{Results{schema:1,run_id:"run-01".into(),cases}}
#[test]
fn all_pass_and_plan_order(){let t=Temp::new();let r=results(vec![t.case("DMA",CaseStatus::Pass),t.case("BOOT",CaseStatus::Pass)]);let v=audit(&plan(),&r,&t.0).unwrap();assert_eq!(v.status,Overall::Pass);assert_eq!(v.passed,2);assert_eq!(v.cases[0].id,"BOOT");}
#[test]
fn failure_has_priority_over_missing(){let t=Temp::new();let r=results(vec![t.case("BOOT",CaseStatus::Fail)]);let v=audit(&plan(),&r,&t.0).unwrap();assert_eq!(v.status,Overall::Fail);assert_eq!((v.failed,v.missing),(1,1));}
#[test]
fn skip_and_error_are_not_pass(){let t=Temp::new();let r=results(vec![Case{id:"BOOT".into(),status:CaseStatus::Skip,evidence:None},t.case("DMA",CaseStatus::Error)]);let v=audit(&plan(),&r,&t.0).unwrap();assert_eq!(v.status,Overall::Incomplete);assert_eq!((v.skipped,v.errors),(1,1));}
#[test]
fn missing_is_not_pass(){let t=Temp::new();let v=audit(&plan(),&results(vec![]),&t.0).unwrap();assert_eq!(v.status,Overall::Incomplete);assert_eq!(v.missing,2);}
#[test]
fn same_size_tampering(){let t=Temp::new();let c=t.case("BOOT",CaseStatus::Pass);let p=t.0.join("BOOT.log");let mut data=fs::read(&p).unwrap();data[0]^=1;fs::write(p,data).unwrap();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::DigestMismatch("BOOT.log".into())));}
#[test]
fn truncated_log(){let t=Temp::new();let c=t.case("BOOT",CaseStatus::Pass);fs::write(t.0.join("BOOT.log"),b"x").unwrap();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::SizeMismatch("BOOT.log".into())));}
#[test]
fn missing_log_and_missing_descriptor(){let t=Temp::new();let c=t.case("BOOT",CaseStatus::Pass);fs::remove_file(t.0.join("BOOT.log")).unwrap();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::FileAccess("BOOT.log".into())));let c=Case{id:"BOOT".into(),status:CaseStatus::Pass,evidence:None};assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::MissingEvidence("BOOT".into())));}
#[test]
fn duplicate_unknown_and_empty_plan(){let t=Temp::new();let a=t.case("BOOT",CaseStatus::Pass);let b=t.case("BOOT",CaseStatus::Pass);assert_eq!(audit(&plan(),&results(vec![a,b]),&t.0),Err(AuditError::DuplicateResultId("BOOT".into())));let c=t.case("OTHER",CaseStatus::Pass);assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::UnexpectedId("OTHER".into())));let mut p=plan();p.required.push("BOOT".into());assert_eq!(audit(&p,&results(vec![]),&t.0),Err(AuditError::DuplicatePlanId("BOOT".into())));p.required.clear();assert_eq!(audit(&p,&results(vec![]),&t.0),Err(AuditError::EmptyPlan));}
#[test]
fn run_and_schema_mismatch(){let t=Temp::new();let mut r=results(vec![]);r.run_id="other".into();assert_eq!(audit(&plan(),&r,&t.0),Err(AuditError::RunId));r.schema=2;assert_eq!(audit(&plan(),&r,&t.0),Err(AuditError::Schema));}
#[test]
fn path_traversal_and_absolute_paths(){let t=Temp::new();for path in ["../outside","/etc/passwd","a/../BOOT.log","a//b","C:\\boot.log","./BOOT.log"]{let mut c=t.case("BOOT",CaseStatus::Pass);c.evidence.as_mut().unwrap().path=path.into();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::InvalidPath(path.into())));}}
#[test]
#[cfg(unix)]
fn symlink_rejected(){let t=Temp::new();let mut c=t.case("BOOT",CaseStatus::Pass);std::os::unix::fs::symlink("BOOT.log",t.0.join("alias.log")).unwrap();c.evidence.as_mut().unwrap().path="alias.log".into();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::InvalidPath("alias.log".into())));}
#[test]
fn reused_evidence_and_invalid_digest(){let t=Temp::new();let a=t.case("BOOT",CaseStatus::Pass);let mut b=t.case("DMA",CaseStatus::Pass);b.evidence.as_mut().unwrap().path="BOOT.log".into();assert_eq!(audit(&plan(),&results(vec![a,b]),&t.0),Err(AuditError::ReusedPath("BOOT.log".into())));let mut c=t.case("BOOT",CaseStatus::Pass);c.evidence.as_mut().unwrap().sha256="00".into();assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::InvalidHash("BOOT.log".into())));}
#[test]
fn empty_and_oversize_evidence(){let t=Temp::new();for bytes in [0,MAX_EVIDENCE+1]{let mut c=t.case("BOOT",CaseStatus::Pass);c.evidence.as_mut().unwrap().bytes=bytes;assert_eq!(audit(&plan(),&results(vec![c]),&t.0),Err(AuditError::EvidenceLimit("BOOT.log".into())));}}
#[test]
fn strict_json_schema(){assert!(serde_json::from_str::<Plan>(r#"{"schema":1,"run_id":"r","required":["A"],"unexpected":1}"#).is_err());assert!(serde_json::from_str::<Results>(r#"{"schema":1,"run_id":"r","cases":[{"id":"A","status":"PENDING","evidence":null}]}"#).is_err());}
