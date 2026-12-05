import { useState } from 'react'
import type { Anime } from '../lib/types'
import { STATUSES } from '../lib/types'
import { MAX_FAVORITES, createCollection, setStatus, toggleFavorite, toggleInCollection, useData } from '../lib/store'
import { Modal, toast } from './ui'
import { ICheck, IFolder, IHeart, IPlus } from './Icons'

/** Окно «В список»: статус, «Любимое» и подборки — как шторка статуса в приложении. */
export function ListMenu({ anime, onClose }: { anime: Anime; onClose: () => void }) {
  const entry = useData((s) => s.entries[anime.id])
  const collections = useData((s) => s.collections)
  const [newName, setNewName] = useState('')

  return (
    <Modal title="В список" onClose={onClose}>
      <div className="sheet-list">
        {STATUSES.map((s) => {
          const active = entry?.status === s.key
          return (
            <button
              key={s.key}
              className={`sheet-row ${active ? 'active' : ''}`}
              onClick={() => {
                setStatus(anime, active ? null : s.key)
                onClose()
              }}
            >
              <span className="dot" style={{ background: s.color }} />
              <span className="grow">{s.title}</span>
              {active && <ICheck size={18} />}
            </button>
          )
        })}
        <button
          className={`sheet-row ${entry?.favorite ? 'active' : ''}`}
          onClick={() => {
            if (!toggleFavorite(anime)) toast(`В «Любимом» уже ${MAX_FAVORITES} тайтлов`)
          }}
        >
          <IHeart size={18} filled={entry?.favorite} style={{ color: 'var(--accent)' }} />
          <span className="grow">{entry?.favorite ? 'В любимом' : 'В любимое'}</span>
          {entry?.favorite && <ICheck size={18} />}
        </button>
      </div>

      <div className="sheet-sub">Подборки</div>
      <div className="sheet-list">
        {collections.map((c) => {
          const inside = c.items.some((a) => a.id === anime.id)
          return (
            <button key={c.id} className={`sheet-row ${inside ? 'active' : ''}`} onClick={() => toggleInCollection(c.id, anime)}>
              <IFolder size={18} />
              <span className="grow">{c.name}</span>
              <span className="muted">{c.items.length}</span>
              {inside && <ICheck size={18} />}
            </button>
          )
        })}
        <form
          className="sheet-new"
          onSubmit={(e) => {
            e.preventDefault()
            if (!newName.trim()) return
            const c = createCollection(newName)
            toggleInCollection(c.id, anime)
            setNewName('')
            toast(`Добавлено в «${c.name}»`)
          }}
        >
          <input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Новая подборка" maxLength={40} />
          <button className="btn btn-soft" type="submit" disabled={!newName.trim()}>
            <IPlus size={18} />
          </button>
        </form>
      </div>
    </Modal>
  )
}
