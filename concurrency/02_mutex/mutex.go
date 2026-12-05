package mutex

import (
	"primitives/internal/futex"
	"sync/atomic"
)

const (
	free = iota
	held
	contended
)

type Mutex struct {
	state uint32
}

func (m *Mutex) Lock() {
	if atomic.CompareAndSwapUint32(&m.state, free, held) {
		return
	}

	for i := 0; i < 100; i++ {
		if atomic.LoadUint32(&m.state) == free && atomic.CompareAndSwapUint32(&m.state, free, held) {
			return
		}
	}

	for atomic.SwapUint32(&m.state, contended) != free {
		futex.Wait(&m.state, contended)
	}
}

func (m *Mutex) TryLock() bool {
	return atomic.CompareAndSwapUint32(&m.state, free, held)
}

func (m *Mutex) Unlock() {
	prev_state := atomic.SwapUint32(&m.state, free)
	if prev_state == free {
		panic("a")
	}
	if prev_state == contended {
		futex.Wake(&m.state)
	}
}
