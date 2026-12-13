package spinlock

import (
	"sync/atomic"
)

type Spinlock struct {
	locked atomic.Bool
}

func (s *Spinlock) Lock() {
	for {
		if s.locked.CompareAndSwap(false, true) {
			return
		}
	}
}

func (s *Spinlock) TryLock() bool {
	if !s.locked.Swap(true) {
		return true
	}
	return false
}

func (s *Spinlock) Unlock() {
	if s.locked.Load() {
		s.locked.Store(false)
	} else {
		panic("a")
	}
}

type TTAS struct {
	locked atomic.Bool
}

func (s *TTAS) Lock() {
	for !s.locked.Load() {
		if s.locked.CompareAndSwap(false, true) {
			return
		}
	}
}

func (s *TTAS) TryLock() bool {
	if !s.locked.Swap(true) {
		return true
	}
	return false
}

func (s *TTAS) Unlock() {
	for {
		if s.locked.Swap(false) {
			return
		} else {
			panic("a")
		}
	}
}
