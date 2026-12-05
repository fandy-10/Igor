import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import type { AnimeCollection } from '../lib/types'
import { STATUSES } from '../lib/types'
import { createCollection, deleteCollection, favoritesOf, listOf, renameCollection, toggleInCollection, useData } from '../lib/store'
import { AnimeCard, Empty, Grid, Modal } from '../components/ui'
import { Poster } from '../components/Poster'
import { IClose, IEdit, IFolder, IPlus, ITrash } from '../components/Icons'

const countWord = (n: number) => {
  const m10 = n % 10
  const m100 = n % 100
  if (m10 === 1 && m100 !== 11) return `${n} тайтл`
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return `${n} тайтла`
  return `${n} тайтлов`
}

/** «Мои списки»: статусы, «Любимое» (места №1–№10) и подборки — общие с приложением. */
export default function Lists() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'WATCHING'
  const data = useData((s) => s)
  const favorites = useMemo(() => favoritesOf(data), [data])
  const setTab = (t: string) => setParams({ tab: t }, { replace: true })

  const tabs = [
    ...STATUSES.map((s) => ({ key: s.key as string, title: s.title, count: listOf(data, s.key).length, color: s.color })),
    { key: 'fav', title: 'Любимое', count: favorites.length, color: 'var(--accent)' },
    { key: 'col', title: 'Подборки', count: data.collections.length, color: '#8B8BFF' },
  ]
  const status = STATUSES.find((s) => s.key === tab)

  return (
    <div className="page">
      <h1 className="page-title">Мои списки</h1>
      <div className="chips chips-scroll">
        {tabs.map((t) => (
          <button key={t.key} className={`chip ${tab === t.key ? 'on' : ''}`} onClick={() => setTab(t.key)}>
            <span className="dot" style={{ background: t.color }} />
            {t.title}
            <span className="chip-count">{t.count}</span>
          </button>
        ))}
      </div>
      {status &&
        (() => {
          const list = listOf(data, status.key)
          return list.length ? (
            <Grid>
              {list.map((e) => (
                <AnimeCard key={e.anime.id} anime={e.anime} />
              ))}
            </Grid>
          ) : (
            <Empty title={`В «${status.title}» пусто`} text="Откройте тайтл и нажмите «В список».">
              <Link to="/catalog" className="btn btn-accent">
                В каталог
              </Link>
            </Empty>
          )
        })()}
      {tab === 'fav' &&
        (favorites.length ? (
          <Grid>
            {favorites.map((e, i) => (
              <div key={e.anime.id} className="fav-wrap">
                <span className="fav-place">№{i + 1}</span>
                <AnimeCard anime={e.anime} />
              </div>
            ))}
          </Grid>
        ) : (
          <Empty title="Любимое пусто" text="До 10 самых любимых тайтлов — нажмите сердечко на странице тайтла." />
        ))}
      {tab === 'col' && <Collections />}
    </div>
  )
}

function Collections() {
  const collections = useData((s) => s.collections)
  const [params, setParams] = useSearchParams()
  const openId = params.get('c')
  const open = collections.find((c) => c.id === openId)
  const [creating, setCreating] = useState(false)
  if (open) return <CollectionView c={open} onBack={() => setParams({ tab: 'col' }, { replace: true })} />
  return (
    <>
      <div className="col-grid">
        <button className="col-card col-new" onClick={() => setCreating(true)}>
          <IPlus size={28} />
          <span>Новая подборка</span>
        </button>
        {collections.map((c) => (
          <button key={c.id} className="col-card" onClick={() => setParams({ tab: 'col', c: c.id }, { replace: true })}>
            <div className="col-collage">
              {c.items.slice(0, 4).map((a) => (
                <Poster key={a.id} anime={a} />
              ))}
              {c.items.length === 0 && <IFolder size={34} />}
            </div>
            <div className="col-name">{c.name}</div>
            <div className="card-sub">{countWord(c.items.length)}</div>
          </button>
        ))}
      </div>
      {creating && (
        <NameDialog
          title="Новая подборка"
          initial=""
          onClose={() => setCreating(false)}
          onSave={(n) => {
            const c = createCollection(n)
            setParams({ tab: 'col', c: c.id }, { replace: true })
          }}
        />
      )}
    </>
  )
}

function CollectionView({ c, onBack }: { c: AnimeCollection; onBack: () => void }) {
  const [renaming, setRenaming] = useState(false)
  const [confirm, setConfirm] = useState(false)
  return (
    <>
      <div className="col-head">
        <button className="btn btn-ghost" onClick={onBack}>
          ← Подборки
        </button>
        <h2 className="grow">{c.name}</h2>
        <button className="icon-btn" onClick={() => setRenaming(true)} aria-label="Переименовать">
          <IEdit size={18} />
        </button>
        <button className="icon-btn danger" onClick={() => setConfirm(true)} aria-label="Удалить">
          <ITrash size={18} />
        </button>
      </div>
      {c.items.length ? (
        <Grid>
          {c.items.map((a) => (
            <div key={a.id} className="removable">
              <AnimeCard anime={a} />
              <button className="remove-btn" onClick={() => toggleInCollection(c.id, a)} aria-label="Убрать из подборки">
                <IClose size={14} />
              </button>
            </div>
          ))}
        </Grid>
      ) : (
        <Empty title="Подборка пуста" text="На странице тайтла нажмите «В список» и отметьте эту подборку." />
      )}
      {renaming && <NameDialog title="Переименовать" initial={c.name} onClose={() => setRenaming(false)} onSave={(n) => renameCollection(c.id, n)} />}
      {confirm && (
        <Modal title="Удалить подборку?" onClose={() => setConfirm(false)}>
          <p className="muted">«{c.name}» удалится на всех устройствах. Тайтлы останутся в ваших списках.</p>
          <div className="modal-actions">
            <button className="btn btn-soft" onClick={() => setConfirm(false)}>
              Отмена
            </button>
            <button
              className="btn btn-danger"
              onClick={() => {
                deleteCollection(c.id)
                onBack()
              }}
            >
              Удалить
            </button>
          </div>
        </Modal>
      )}
    </>
  )
}

function NameDialog({ title, initial, onClose, onSave }: { title: string; initial: string; onClose: () => void; onSave: (n: string) => void }) {
  const [name, setName] = useState(initial)
  return (
    <Modal title={title} onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          if (!name.trim()) return
          onSave(name)
          onClose()
        }}
      >
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Например, «Любимые сёнены»" maxLength={40} autoFocus />
        <div className="modal-actions">
          <button type="button" className="btn btn-soft" onClick={onClose}>
            Отмена
          </button>
          <button type="submit" className="btn btn-accent" disabled={!name.trim()}>
            Сохранить
          </button>
        </div>
      </form>
    </Modal>
  )
}
