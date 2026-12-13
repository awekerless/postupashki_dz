package waitgroup

import (
	"primitives/internal/futex"
	"sync/atomic"
)

type WaitGroup struct {
	count uint32
}

func (wg *WaitGroup) Add(delta int) {
	new := int32(atomic.AddUint32(&wg.count, uint32(delta)))
	if new < 0 {
		panic("a")
	}
	if new == 0 {
		futex.WakeAll(&wg.count)
	}
}

func (wg *WaitGroup) Done() {
	wg.Add(-1)
}

func (wg *WaitGroup) Wait() {
	for {
		cur := atomic.LoadUint32(&wg.count)
		if cur == 0 {
			return
		}
		futex.Wait(&wg.count, cur)
	}
}
