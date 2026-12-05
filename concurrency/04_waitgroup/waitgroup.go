package waitgroup

import (
	"primitives/internal/futex"
	"sync/atomic"
)

type WaitGroup struct {
	count uint32
}

func (wg *WaitGroup) Add(delta int) {
	atomic.AddUint32(&wg.count, uint32(delta))
}

func (wg *WaitGroup) Done() {
	delta := -1
	cur := atomic.LoadUint32(&wg.count)
	new := atomic.AddUint32(&wg.count, uint32(delta))
	if new > cur {
		panic("a")
	}
	if new == 0 {
		futex.WakeAll(&wg.count)
	}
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
