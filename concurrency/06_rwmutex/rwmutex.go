package rwmutex

import (
	"primitives/internal/futex"
	"sync/atomic"
)

const writer = 1 << 31

type RWMutex struct {
	state uint32
}

func (rw *RWMutex) RLock() {
	for {
		cur := atomic.LoadUint32(&rw.state)
		if cur&writer != 0 {
			futex.Wait(&rw.state, cur)
			continue
		}
		if atomic.CompareAndSwapUint32(&rw.state, cur, cur+1) {
			return
		}
	}
}

func (rw *RWMutex) RUnlock() {
	for {
		cur := atomic.LoadUint32(&rw.state)
		if cur&writer != 0 {
			panic("a")
		}
		if cur == 0 {
			panic("a")
		}
		if atomic.CompareAndSwapUint32(&rw.state, cur, cur-1) {
			if cur-1 == 0 {
				futex.WakeAll(&rw.state)
			}
			return
		}
	}
}

func (rw *RWMutex) Lock() {
	for {
		cur := atomic.LoadUint32(&rw.state)
		if cur == 0 {
			if atomic.CompareAndSwapUint32(&rw.state, 0, writer) {
				return
			}
			continue
		}
		futex.Wait(&rw.state, cur)
	}
}

func (rw *RWMutex) Unlock() {
	if !atomic.CompareAndSwapUint32(&rw.state, writer, 0) {
		panic("a")
	}
	futex.WakeAll(&rw.state)
}
