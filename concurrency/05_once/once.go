package once

import (
	"primitives/internal/futex"
	"sync/atomic"
)

const (
	no_one_do = iota
	some_one_do
	done
)

type Once struct {
	state uint32
}

func (o *Once) Do(f func()) {
	if atomic.CompareAndSwapUint32(&o.state, no_one_do, some_one_do) {
		defer func() {
			if r := recover(); r != nil {
				atomic.StoreUint32(&o.state, done)
				return
			}
		}()
		f()
		atomic.StoreUint32(&o.state, done)
	}
	for {
		if atomic.LoadUint32(&o.state) == some_one_do {
			futex.Wait(&o.state, some_one_do)
		}
		if atomic.LoadUint32(&o.state) == done {
			futex.WakeAll(&o.state)
			return
		}
	}
}

func (o *Once) Done() bool {
	return atomic.LoadUint32(&o.state) == done
}
