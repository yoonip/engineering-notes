use rust_link_margin_lab::grid::*;
fn make(rows:&str)->String{format!("{HEADER}\n{rows}")}
fn read(xs:Vec<i32>,ys:Vec<i32>,s:&str)->Result<Grid,Error>{Grid::from_csv(xs,ys,s.as_bytes(),0.05,1e-3)}
const P:&str="4000,0,1";
#[test]
fn disconnected_diagonal_is_not_connected(){
    let s=make(&format!("0,0,{P}\n1,1,{P}\n2,2,{P}\n"));
    let g=read(vec![0,1,2],vec![0,1,2],&s).unwrap();
    let r=g.analyze(1,1).unwrap();
    assert_eq!(r.cells,[3,0,0,0,6]);assert_eq!(r.connected_pass,1);
    assert_eq!(r.phase.unwrap(),AxisSpan{low:1,high:1,low_stop:Stop::Cell(Cell::Missing),high_stop:Stop::Cell(Cell::Missing)});
}
#[test]
fn center_failure_has_no_margin(){
    let g=read(vec![0,1],vec![0],&make(&format!("0,0,1000,10,1\n1,0,{P}\n"))).unwrap();
    let r=g.analyze(0,0).unwrap();
    assert_eq!(r.center,Cell::Fail);assert_eq!(r.connected_pass,0);assert_eq!(r.phase,None);
    assert_eq!(g.analyze(2,0),Err(Error::Center));
}
#[test]
fn explicit_axes_detect_absent_edge(){
    let g=read(vec![-2,0,3],vec![0],&make(&format!("-2,0,{P}\n0,0,{P}\n"))).unwrap();
    let r=g.analyze(0,0).unwrap();
    assert_eq!(r.cells,[2,0,0,0,1]);
    assert_eq!(r.phase,Some(AxisSpan{low:-2,high:0,low_stop:Stop::GridEdge,high_stop:Stop::Cell(Cell::Missing)}));
    assert_eq!(r.threshold.unwrap().high_stop,Stop::GridEdge);
}
#[test]
fn rejects_duplicates_unknown_points_and_invalid_data(){
    assert!(matches!(read(vec![0],vec![0],&make(&format!("0,0,{P}\n0,0,{P}\n"))),Err(Error::Duplicate(3))));
    assert!(matches!(read(vec![0],vec![0],&make(&format!("1,0,{P}\n"))),Err(Error::UnexpectedPoint(2))));
    assert!(matches!(read(vec![0],vec![0],&make("0,0,1,2,1\n")),Err(Error::Row(2))));
    assert!(matches!(read(vec![0,0],vec![0],&make("")),Err(Error::Axes)));
    assert!(matches!(read(vec![0],vec![0],"wrong\n"),Err(Error::Header)));
}
#[test]
fn center_component_can_be_larger_than_axis_spans(){
    let s=make(&format!("0,0,{P}\n1,0,{P}\n1,1,{P}\n2,1,{P}\n"));
    let g=read(vec![0,1,2],vec![0,1],&s).unwrap();
    let r=g.analyze(0,0).unwrap();
    assert_eq!(r.connected_pass,4);
    assert_eq!(r.phase.unwrap().high,1);assert_eq!(r.threshold.unwrap().high,0);
}
