'use client'
import { useEffect, useRef, useState } from 'react'

// A sparse, generative electric piano. Created only after a user gesture.
export function Sound() {
  const [on, setOn] = useState(false)
  const audio = useRef<AudioContext | null>(null)
  const activeBus = useRef<GainNode | null>(null)
  const suspendTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)

  useEffect(
    () => () => {
      clearTimeout(suspendTimer.current)
      activeBus.current?.disconnect()
      activeBus.current = null
      void audio.current?.close()
    },
    [],
  )

  useEffect(() => {
    const ctx = audio.current
    if (!ctx || !on) return
    clearTimeout(suspendTimer.current)
    activeBus.current?.disconnect()
    let active = true
    const bus = ctx.createGain()
    activeBus.current = bus
    bus.gain.value = 0.12
    bus.connect(ctx.destination)
    const chords = [
      [48, 55, 62, 64, 71],
      [45, 52, 60, 67, 71],
      [41, 48, 55, 64, 69],
      [43, 50, 60, 62, 69],
    ]
    let step = 0
    function play() {
      if (!ctx || !active) return
      const chord = chords[Math.floor(step++ / 2) % 4]
      chord.forEach((note, i) => {
        if (i === 4 && Math.random() < 0.4) return
        const voice = ctx.createOscillator(),
          env = ctx.createGain()
        voice.frequency.value = 440 * 2 ** ((note - 69) / 12)
        const t = ctx.currentTime + i * 0.13 + Math.random() * 0.16
        env.gain.setValueAtTime(0, t)
        env.gain.linearRampToValueAtTime(0.36 - i * 0.045, t + 0.14)
        env.gain.exponentialRampToValueAtTime(0.0001, t + 5.7)
        voice.connect(env).connect(bus)
        voice.start(t)
        voice.stop(t + 6)
      })
    }
    function woof() {
      if (!ctx || !active) return
      const now = ctx.currentTime
      for (const delay of [0, 0.205]) {
        const voice = ctx.createOscillator(),
          gain = ctx.createGain()
        const start = now + delay
        voice.type = 'triangle'
        voice.frequency.setValueAtTime(350, start)
        voice.frequency.exponentialRampToValueAtTime(568, start + 0.039)
        voice.frequency.exponentialRampToValueAtTime(163, start + 0.14)
        gain.gain.setValueAtTime(0.0001, start)
        gain.gain.exponentialRampToValueAtTime(0.65, start + 0.022)
        gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.15)
        voice.connect(gain).connect(bus)
        voice.start(start)
        voice.stop(start + 0.16)
      }
    }
    window.addEventListener('pet-shih-tzu', woof)
    play()
    const id = setInterval(play, 3125)
    return () => {
      active = false
      window.removeEventListener('pet-shih-tzu', woof)
      clearInterval(id)
      bus.gain.setTargetAtTime(0, ctx.currentTime, 0.045)
      suspendTimer.current = setTimeout(() => {
        bus.disconnect()
        if (activeBus.current === bus) activeBus.current = null
        if (ctx.state === 'running') void ctx.suspend()
      }, 350)
    }
  }, [on])

  async function toggle() {
    if (on) {
      setOn(false)
      return
    }
    try {
      clearTimeout(suspendTimer.current)
      audio.current ??= new AudioContext()
      await audio.current.resume()
      setOn(true)
    } catch {
      setOn(false)
    }
  }

  return (
    <button
      type="button"
      className="control sound"
      title={on ? 'Mute ambient sound' : 'Play ambient sound'}
      aria-pressed={on}
      onClick={() => void toggle()}
    >
      <span className="sound-bars" aria-hidden="true">
        {[5, 12, 18, 9, 5].map((h, i) => (
          <i key={i} style={{ height: h, animationDelay: -i * 0.32 + 's' }} />
        ))}
      </span>
      <span className="sound-label">
        Sound <span aria-hidden="true">{on ? 'on' : 'off'}</span>
      </span>
    </button>
  )
}
