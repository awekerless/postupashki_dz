package barrier

import (
	"primitives/internal/futex"
	"sync/atomic"
)

type Barrier struct {
	need    uint32
	arrived uint32
	round   uint32
}

func New(n int) *Barrier {
	return &Barrier{need: uint32(n), arrived: 0, round: 1}
}

func (b *Barrier) Wait() {
	cur_r := atomic.LoadUint32(&b.round)
	new := atomic.AddUint32(&b.arrived, 1)
	if new == atomic.LoadUint32(&b.need) {
		atomic.StoreUint32(&b.arrived, 0)
		atomic.AddUint32(&b.round, 1)
		futex.WakeAll(&b.round)
		return
	}
	for cur_r == atomic.LoadUint32(&b.round) {
		futex.Wait(&b.round, cur_r)
	}
}
