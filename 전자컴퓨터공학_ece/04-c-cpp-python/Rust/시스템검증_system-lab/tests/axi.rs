use rust_system_lab::axi::*;
fn channel<T>(payload:T,ready:bool)->Channel<T>{Channel{valid:true,ready,payload}}
#[test]
fn independent_aw_w_and_fifo_order(){
    let mut m=Monitor::new(2);
    m.observe(Cycle{w:channel((99,15),true),..Cycle::default()}).unwrap();
    m.observe(Cycle{aw:channel(4,true),..Cycle::default()}).unwrap();
    m.observe(Cycle{aw:channel(8,true),w:channel((7,3),true),..Cycle::default()}).unwrap();
    let e=m.observe(Cycle{b:channel(0,true),..Cycle::default()}).unwrap();
    assert_eq!(e,vec![Event::WriteResponse{address:4,data:WriteData{value:99,strobe:15},response:0}]);
    let e=m.observe(Cycle{b:channel(2,true),..Cycle::default()}).unwrap();
    assert_eq!(e,vec![Event::WriteResponse{address:8,data:WriteData{value:7,strobe:3},response:2}]);
    assert_eq!(m.finish(),Ok(()));assert_eq!(m.completed(),2);
}
#[test]
fn read_stall_and_transactional_error_recovery(){
    let mut m=Monitor::new(2);
    m.observe(Cycle{ar:channel(12,true),..Cycle::default()}).unwrap();
    m.observe(Cycle{r:channel((42,0),false),..Cycle::default()}).unwrap();
    assert_eq!(m.observe(Cycle{r:channel((43,0),true),..Cycle::default()}),Err(Violation::PayloadChanged("R")));
    assert_eq!(m.observe(Cycle::default()),Err(Violation::ValidDropped("R")));
    let e=m.observe(Cycle{r:channel((42,0),true),..Cycle::default()}).unwrap();
    assert_eq!(e,vec![Event::ReadResponse{address:12,data:ReadData{value:42,response:0}}]);
    assert_eq!(m.finish(),Ok(()));
}
#[test]
fn unsolicited_and_early_response(){
    let mut m=Monitor::new(2);
    assert_eq!(m.observe(Cycle{b:channel(0,false),..Cycle::default()}),Err(Violation::UnsolicitedB));
    assert_eq!(m.observe(Cycle{ar:channel(4,true),r:channel((7,0),true),..Cycle::default()}),Err(Violation::UnsolicitedR));
    assert_eq!(m.finish(),Ok(()));
    assert_eq!(m.completed(),0);
}
#[test]
fn strobe_response_and_capacity(){
    let mut m=Monitor::new(1);
    assert_eq!(m.observe(Cycle{w:channel((1,16),true),..Cycle::default()}),Err(Violation::InvalidStrobe));
    assert_eq!(m.observe(Cycle{b:channel(1,true),..Cycle::default()}),Err(Violation::InvalidResponse));
    m.observe(Cycle{aw:channel(4,true),..Cycle::default()}).unwrap();
    assert_eq!(m.observe(Cycle{aw:channel(8,true),..Cycle::default()}),Err(Violation::Capacity("AW")));
    assert_eq!(m.finish(),Err(Violation::Unfinished));
    m.observe(Cycle{w:channel((9,15),true),..Cycle::default()}).unwrap();
    m.observe(Cycle{b:channel(0,true),..Cycle::default()}).unwrap();
    assert_eq!(m.finish(),Ok(()));
}
#[test]
fn all_aw_w_arrival_offsets(){
    // Exercise 49 combinations, including equal-cycle, AW-first and W-first.
    for aw_at in 0..7{for w_at in 0..7{
        let mut m=Monitor::new(1);
        for time in 0..7{
            let mut c=Cycle::default();
            if time==aw_at{c.aw=channel(0x1000,true);}
            if time==w_at{c.w=channel((0xab,5),true);}
            m.observe(c).unwrap();
        }
        let e=m.observe(Cycle{b:channel(0,true),..Cycle::default()}).unwrap();
        assert_eq!(e,vec![Event::WriteResponse{address:0x1000,data:WriteData{value:0xab,strobe:5},response:0}]);
        assert_eq!(m.finish(),Ok(()));
    }}
}
#[test]
fn csv_width_and_bit_validation(){
    assert!(parse_csv_line("0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0").is_ok());
    assert_eq!(parse_csv_line("0,0"),Err("missing column"));
    assert_eq!(parse_csv_line("2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0"),Err("invalid bit"));
    assert_eq!(parse_csv_line("0,0,0,0,0,0,256,0,0,0,0,0,0,0,0,0,0"),Err("field out of range"));
}
