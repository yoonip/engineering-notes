//! Sampled Shmoo analysis. Missing or unqualified points never bridge a pass region.
use crate::ber::{self,Status};
use std::{collections::{BTreeMap,VecDeque},io::BufRead};
pub const HEADER:&str="phase_mui,threshold_mv,bits,errors,locked";
pub const MAX_POINTS:usize=4096;
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Cell{Pass,Fail,Insufficient,Unlock,Missing}
impl From<Status> for Cell{
    fn from(s:Status)->Self{match s{Status::Qualified=>Self::Pass,Status::ObservedFailure=>Self::Fail,
        Status::Insufficient=>Self::Insufficient,Status::Unlock=>Self::Unlock}}
}
impl Cell{
    pub fn label(self)->&'static str{match self{Self::Pass=>"PASS",Self::Fail=>"FAIL",
        Self::Insufficient=>"INSUFFICIENT",Self::Unlock=>"UNLOCK",Self::Missing=>"MISSING"}}
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Stop{GridEdge,Cell(Cell)}
impl Stop{pub fn label(self)->&'static str{match self{Self::GridEdge=>"GRID_EDGE",Self::Cell(c)=>c.label()}}}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct AxisSpan{pub low:i32,pub high:i32,pub low_stop:Stop,pub high_stop:Stop}
#[derive(Debug,PartialEq,Eq)]
pub struct Report{pub cells:[usize;5],pub connected_pass:usize,pub center:Cell,
    pub phase:Option<AxisSpan>,pub threshold:Option<AxisSpan>}
#[derive(Debug,PartialEq,Eq)]
pub enum Error{Axes,Center,Header,Row(usize),Duplicate(usize),UnexpectedPoint(usize),Read,Statistics}

pub struct Grid{xs:Vec<i32>,ys:Vec<i32>,cells:Vec<Cell>}
fn axis(a:&[i32])->bool{!a.is_empty()&&a.windows(2).all(|w|w[0]<w[1])}
fn cell_index(c:Cell)->usize{match c{Cell::Pass=>0,Cell::Fail=>1,Cell::Insufficient=>2,Cell::Unlock=>3,Cell::Missing=>4}}

impl Grid{
    pub fn from_csv(xs:Vec<i32>,ys:Vec<i32>,reader:impl BufRead,alpha:f64,target:f64)->Result<Self,Error>{
        if !axis(&xs)||!axis(&ys)||xs.len().checked_mul(ys.len()).is_none_or(|n|n>MAX_POINTS){
            return Err(Error::Axes);
        }
        // Validate statistics even when the CSV contains no measurements.
        ber::classify(0,0,true,alpha,target).map_err(|_|Error::Statistics)?;
        let nx=xs.len();let ny=ys.len();
        let xmap:BTreeMap<_,_>=xs.iter().enumerate().map(|(i,v)|(*v,i)).collect();
        let ymap:BTreeMap<_,_>=ys.iter().enumerate().map(|(i,v)|(*v,i)).collect();
        let mut cells=vec![Cell::Missing;nx*ny];
        let mut seen=vec![false;nx*ny];
        let mut lines=reader.lines();
        if lines.next().ok_or(Error::Header)?.map_err(|_|Error::Read)?!=HEADER{return Err(Error::Header);}
        for(i,line)in lines.enumerate(){
            let line=line.map_err(|_|Error::Read)?;let row=i+2;
            if i>=MAX_POINTS||line.len()>256{return Err(Error::Row(row));}
            let cols:Vec<_>=line.split(',').collect();
            let [x,y,n,k,lock]=cols.as_slice()else{return Err(Error::Row(row));};
            let(x,y):(i32,i32)=(x.parse().map_err(|_|Error::Row(row))?,y.parse().map_err(|_|Error::Row(row))?);
            let n=n.parse().map_err(|_|Error::Row(row))?;
            let k=k.parse().map_err(|_|Error::Row(row))?;
            let locked=match *lock{"1"=>true,"0"=>false,_=>return Err(Error::Row(row))};
            let ix=*xmap.get(&x).ok_or(Error::UnexpectedPoint(row))?;
            let iy=*ymap.get(&y).ok_or(Error::UnexpectedPoint(row))?;
            let index=iy*nx+ix;
            if seen[index]{return Err(Error::Duplicate(row));}
            seen[index]=true;
            cells[index]=ber::classify(n,k,locked,alpha,target).map_err(|_|Error::Row(row))?.status.into();
        }
        Ok(Self{xs,ys,cells})
    }
    pub fn cell(&self,x:usize,y:usize)->Cell{self.cells[y*self.xs.len()+x]}
    pub fn axes(&self)->(&[i32],&[i32]){(&self.xs,&self.ys)}
    fn span(axis:&[i32],index:usize,get:impl Fn(usize)->Cell)->AxisSpan{
        let(mut lo,mut hi)=(index,index);
        while lo>0&&get(lo-1)==Cell::Pass{lo-=1;}
        while hi+1<axis.len()&&get(hi+1)==Cell::Pass{hi+=1;}
        AxisSpan{low:axis[lo],high:axis[hi],
            low_stop:if lo==0{Stop::GridEdge}else{Stop::Cell(get(lo-1))},
            high_stop:if hi+1==axis.len(){Stop::GridEdge}else{Stop::Cell(get(hi+1))}}
    }
    /// Find only the four-neighbor PASS component containing the requested center.
    pub fn analyze(&self,center_x:i32,center_y:i32)->Result<Report,Error>{
        let x=self.xs.binary_search(&center_x).map_err(|_|Error::Center)?;
        let y=self.ys.binary_search(&center_y).map_err(|_|Error::Center)?;
        let mut report=Report{cells:[0;5],connected_pass:0,center:self.cell(x,y),phase:None,threshold:None};
        for &c in &self.cells{report.cells[cell_index(c)]+=1;}
        if report.center!=Cell::Pass{return Ok(report);}
        let nx=self.xs.len();let ny=self.ys.len();
        let mut seen=vec![false;self.cells.len()];
        let mut queue=VecDeque::from([(x,y)]);seen[y*nx+x]=true;
        while let Some((cx,cy))=queue.pop_front(){
            report.connected_pass+=1;
            let neighbors=[cx.checked_sub(1).map(|v|(v,cy)),
                (cx+1<nx).then_some((cx+1,cy)),cy.checked_sub(1).map(|v|(cx,v)),
                (cy+1<ny).then_some((cx,cy+1))];
            for (px,py) in neighbors.into_iter().flatten(){
                let id=py*nx+px;
                if !seen[id]&&self.cells[id]==Cell::Pass{seen[id]=true;queue.push_back((px,py));}
            }
        }
        report.phase=Some(Self::span(&self.xs,x,|i|self.cell(i,y)));
        report.threshold=Some(Self::span(&self.ys,y,|i|self.cell(x,i)));
        Ok(report)
    }
}
