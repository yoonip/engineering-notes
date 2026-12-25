use loom::{sync::{Arc,Mutex,atomic::{AtomicU32,AtomicBool,Ordering}},thread};

struct Mailbox { payload:AtomicU32, ready:AtomicBool }
fn publication(store_order:Ordering,load_order:Ordering) {
    loom::model(move || {
        let box_=Arc::new(Mailbox{payload:AtomicU32::new(0),ready:AtomicBool::new(false)});
        let producer=box_.clone();
        let worker=thread::spawn(move ||{
            // Data is prepared before the ownership/publication flag.
            producer.payload.store(42,Ordering::Relaxed);
            producer.ready.store(true,store_order);
        });
        // No join before observing the flag: join would introduce another synchronization edge.
        if box_.ready.load(load_order) {
            assert_eq!(box_.payload.load(Ordering::Relaxed),42,"stale published payload");
        }
        worker.join().unwrap();
    });
}
#[test]
fn release_acquire_publication() { publication(Ordering::Release,Ordering::Acquire); }
#[test]
#[should_panic(expected="stale published payload")]
fn relaxed_publication_mutant() { publication(Ordering::Relaxed,Ordering::Relaxed); }

fn claims(atomic_rmw:bool) {
    loom::model(move ||{
        let slot=Arc::new(AtomicBool::new(false));
        let count=Arc::new(AtomicU32::new(0));
        let mut threads=Vec::new();
        for _ in 0..2 {
            let(s,c)=(slot.clone(),count.clone());
            threads.push(thread::spawn(move ||{
                let acquired=if atomic_rmw {
                    s.compare_exchange(false,true,Ordering::AcqRel,Ordering::Acquire).is_ok()
                } else if !s.load(Ordering::Acquire) {
                    // Deliberate bug: another worker may also see false before either store.
                    s.store(true,Ordering::Release);true
                } else {false};
                if acquired {c.fetch_add(1,Ordering::Relaxed);}
            }));
        }
        for t in threads {t.join().unwrap();}
        assert_eq!(count.load(Ordering::Relaxed),1,"double claim");
    });
}
#[test]
fn atomic_claim_single_owner(){claims(true);}
#[test]
#[should_panic(expected="double claim")]
fn split_load_store_claim_mutant(){claims(false);}

#[test]
fn reset_and_completion_are_serialized(){
    loom::model(||{
        #[derive(Default)]
        struct State{epoch:u32,active:bool,completed:u32,canceled:u32}
        let state=Arc::new(Mutex::new(State{active:true,..State::default()}));
        let other=state.clone();
        let worker=thread::spawn(move||{
            let mut s=other.lock().unwrap();
            // Completion ticket carries epoch 0. The check and consume occur under one lock.
            if s.epoch==0 && s.active {s.active=false;s.completed+=1;}
        });
        {
            let mut s=state.lock().unwrap();
            if s.active{s.active=false;s.canceled+=1;}
            s.epoch+=1;
        }
        worker.join().unwrap();
        let s=state.lock().unwrap();
        assert!(!s.active);
        assert_eq!(s.epoch,1);
        assert_eq!(s.completed+s.canceled,1);
    });
}
