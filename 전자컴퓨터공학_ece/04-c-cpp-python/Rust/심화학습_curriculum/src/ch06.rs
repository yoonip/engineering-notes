// 51-endianness: 엔디언과 바이트 표현
mod topic_51_endianness {
    fn decode_le(b:[u8;4])->u32{u32::from_le_bytes(b)}
    fn encode_be(x:u32)->[u8;4]{x.to_be_bytes()}

    // 예제 1: Little endian
    #[test]
    fn example_1() {
        assert_eq!(decode_le([0x78,0x56,0x34,0x12]),0x12345678);
        assert_eq!(decode_le([0;4]),0);
    }

    // 예제 2: Big endian 왕복
    #[test]
    fn example_2() {
        for x in [0,1,0x12345678,u32::MAX]{
            assert_eq!(u32::from_be_bytes(encode_be(x)),x);
        }
        assert_eq!(encode_be(0x12345678),[0x12,0x34,0x56,0x78]);
    }
}

// 52-alignment: 정렬과 align-up
mod topic_52_alignment {
    fn align_up(x:u64,a:u64)->Option<u64>{
        if !a.is_power_of_two(){return None;}
        let rem=x%a;
        if rem==0{Some(x)}else{x.checked_add(a-rem)}
    }

    // 예제 1: 이미 정렬된 값과 올림
    #[test]
    fn example_1() {
        assert_eq!(align_up(4096,4096),Some(4096));
        assert_eq!(align_up(4097,4096),Some(8192));
        assert_eq!(align_up(0,1),Some(0));
    }

    // 예제 2: 오류와 최대값
    #[test]
    fn example_2() {
        assert_eq!(align_up(3,0),None);
        assert_eq!(align_up(3,3),None);
        assert_eq!(align_up(u64::MAX,4096),None);
    }
}

// 53-bitflags: 비트 마스크와 상태 플래그
mod topic_53_bitflags {
    fn contains(word:u32,mask:u32)->bool{word&mask==mask}
    fn modify(word:u32,set:u32,clear:u32)->Option<u32>{
        if set&clear!=0{return None;}
        Some((word|set)&!clear)
    }

    // 예제 1: 다중 비트 포함 여부
    #[test]
    fn example_1() {
        assert!(contains(0b1101,0b1001));
        assert!(!contains(0b0101,0b1001));
    }

    // 예제 2: 보존과 충돌
    #[test]
    fn example_2() {
        assert_eq!(modify(0b1010,1,8),Some(0b0011));
        assert_eq!(modify(0,2,2),None);
    }
}

// 54-crc32: CRC32와 오류 검출
mod topic_54_crc32 {
    fn crc32(bytes:&[u8])->u32{
        let mut c=u32::MAX;
        for &b in bytes{
            c^=u32::from(b);
            for _ in 0..8{c=if c&1!=0{(c>>1)^0xedb88320}else{c>>1};}
        }
        !c
    }

    // 예제 1: 표준 확인 벡터
    #[test]
    fn example_1() {
        assert_eq!(crc32(b"123456789"),0xcbf43926);
        assert_eq!(crc32(b""),0);
    }

    // 예제 2: 단일 비트 오류 주입
    #[test]
    fn example_2() {
        let original=*b"DMA";
        for i in 0..24{
            let mut mutated=original;mutated[i/8]^=1<<(i%8);
            assert_ne!(crc32(&mutated),crc32(&original));
        }
    }
}

// 55-binary-cursor: 바이너리 커서와 부분 읽기
mod topic_55_binary_cursor {
    struct Cursor<'a>{data:&'a[u8],pos:usize}
    impl<'a> Cursor<'a>{
        fn take(&mut self,n:usize)->Option<&'a[u8]>{
            let end=self.pos.checked_add(n)?;
            let part=self.data.get(self.pos..end)?;
            self.pos=end;Some(part)
        }
        fn u16le(&mut self)->Option<u16>{
            let b:[u8;2]=self.take(2)?.try_into().ok()?;
            Some(u16::from_le_bytes(b))
        }
    }

    // 예제 1: 정상 필드 순차 파싱
    #[test]
    fn example_1() {
        let mut c=Cursor{data:&[0x34,0x12,7],pos:0};
        assert_eq!(c.u16le(),Some(0x1234));
        assert_eq!(c.take(1),Some(&[7][..]));
        assert_eq!(c.pos,3);
    }

    // 예제 2: 실패 시 위치 유지
    #[test]
    fn example_2() {
        let mut c=Cursor{data:&[1],pos:0};
        assert_eq!(c.u16le(),None);
        assert_eq!(c.pos,0);
        assert_eq!(c.take(1),Some(&[1][..]));
        assert_eq!(c.take(usize::MAX),None);
        assert_eq!(c.pos,1);
    }
}

// 56-tlv: TLV 파싱과 가변 길이
mod topic_56_tlv {
    fn parse(mut data:&[u8])->Option<Vec<(u8,&[u8])>>{
        let mut out=vec![];
        while !data.is_empty(){
            let h=data.get(..2)?;let end=2+usize::from(h[1]);
            out.push((h[0],data.get(2..end)?));
            data=data.get(end..)?;
        }
        Some(out)
    }

    // 예제 1: 여러 필드와 0 길이
    #[test]
    fn example_1() {
        assert_eq!(parse(&[1,2,9,8,2,0]),Some(vec![(1,&[9,8][..]),(2,&[][..])]));
        assert_eq!(parse(&[]),Some(vec![]));
    }

    // 예제 2: 잘린 헤더와 데이터
    #[test]
    fn example_2() {
        assert_eq!(parse(&[1]),None);
        assert_eq!(parse(&[1,3,9]),None);
    }
}

// 57-sequence: 순환 시퀀스와 모듈러 차이
mod topic_57_sequence {
    fn newer(a:u16,b:u16)->Option<bool>{
        let d=a.wrapping_sub(b);
        if d==32768{None}else{Some(d!=0 && d<32768)}
    }

    // 예제 1: 일반 순서
    #[test]
    fn example_1() {
        assert_eq!(newer(10,9),Some(true));
        assert_eq!(newer(9,10),Some(false));
        assert_eq!(newer(9,9),Some(false));
    }

    // 예제 2: 랩과 모호한 경계
    #[test]
    fn example_2() {
        assert_eq!(newer(0,65535),Some(true));
        assert_eq!(newer(65535,0),Some(false));
        assert_eq!(newer(32768,0),None);
    }
}

// 58-timeout-budget: 타임아웃과 재시도 예산
mod topic_58_timeout_budget {
    #[derive(Debug,PartialEq,Eq)]
    enum Status{Ready,Busy,Fatal}
    fn poll(xs:&[Status],budget:usize)->Result<usize,&'static str>{
        for (i,s) in xs.iter().take(budget).enumerate(){
            match s{Status::Ready=>return Ok(i+1),Status::Fatal=>return Err("fatal"),Status::Busy=>{}}
        }
        Err("timeout")
    }

    // 예제 1: 일시 상태 뒤 성공
    #[test]
    fn example_1() {
        assert_eq!(poll(&[Status::Busy,Status::Ready],2),Ok(2));
    }

    // 예제 2: 예산 소진과 영구 오류
    #[test]
    fn example_2() {
        assert_eq!(poll(&[Status::Busy,Status::Ready],1),Err("timeout"));
        assert_eq!(poll(&[Status::Fatal,Status::Ready],3),Err("fatal"));
        assert_eq!(poll(&[Status::Ready],0),Err("timeout"));
    }
}

// 59-register-model: Read-modify-write와 W1C 모델
mod topic_59_register_model {
    fn normal_write(_old:u8,value:u8)->u8{value}
    fn w1c(old:u8,value:u8)->u8{old&!value}
    fn clear_one(old:u8,mask:u8)->u8{w1c(old,mask)}

    // 예제 1: 일반 쓰기와 W1C 비교
    #[test]
    fn example_1() {
        assert_eq!(normal_write(0b11,0b01),0b01);
        assert_eq!(w1c(0b11,0b01),0b10);
    }

    // 예제 2: RMW가 잘못된 반례
    #[test]
    fn example_2() {
        let old=0b11;let desired=0b01;
        assert_eq!(clear_one(old,desired),0b10);
        assert_eq!(w1c(old,old|desired),0); // 읽은 다른 상태 비트도 지움
    }
}

// 60-dma-descriptor: DMA 디스크립터의 주소·길이 모델
mod topic_60_dma_descriptor {
    fn valid(addr:u64,len:u64,base:u64,capacity:u64,alignment:u64)->bool{
        if len==0||addr<base||!alignment.is_power_of_two()||!addr.is_multiple_of(alignment){return false;}
        match (addr.checked_add(len),base.checked_add(capacity)){
            (Some(end),Some(limit))=>end<=limit,
            _=>false,
        }
    }

    // 예제 1: 정상 및 끝 경계
    #[test]
    fn example_1() {
        assert!(valid(0x1000,0x100,0x1000,0x1000,64));
        assert!(valid(0x1fc0,64,0x1000,0x1000,64));
        assert!(!valid(0x1fc0,65,0x1000,0x1000,64));
    }

    // 예제 2: 잘못된 디스크립터
    #[test]
    fn example_2() {
        assert!(!valid(0x1001,64,0x1000,4096,64));
        assert!(!valid(0x1000,0,0x1000,4096,64));
        assert!(!valid(u64::MAX-3,8,u64::MAX-3,3,1));
    }
}
