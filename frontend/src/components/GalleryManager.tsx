import { Picture, Plus, TrashBin } from "@gravity-ui/icons"
import { Button, toast } from "@heroui/react"
import { useRef, useState } from "react"

const ALLOWED = new Set(["image/jpeg", "image/png"])
const ACCEPT = ".jpg,.jpeg,.png,image/jpeg,image/png"
const MAX_BYTES = 5 * 1024 * 1024

export type GalleryItem = {
  id: string
  url: string
}

type GalleryManagerProps = {
  title?: string
  items: GalleryItem[]
  limit: number
  busy?: boolean
  onUpload: (file: File) => Promise<void>
  onRemove: (item: GalleryItem, index: number) => Promise<void>
}

export function GalleryManager({
  items,
  limit,
  busy = false,
  onUpload,
  onRemove,
}: GalleryManagerProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [pending, setPending] = useState(false)
  const full = items.length >= limit
  const working = busy || pending

  async function take(file: File | undefined) {
    if (!file || working) return
    if (!ALLOWED.has(file.type)) {
      toast.danger("Formato no permitido", {
        description: "Solo se aceptan imágenes JPG o PNG.",
        timeout: 4000,
      })
      return
    }
    if (file.size > MAX_BYTES) {
      toast.danger("Archivo demasiado grande", {
        description: "La imagen no puede pesar más de 5 MB.",
        timeout: 4000,
      })
      return
    }
    if (full) {
      toast.danger("Límite alcanzado", {
        description: `Solo puedes subir hasta ${limit} imágenes.`,
        timeout: 4000,
      })
      return
    }
    setPending(true)
    try {
      await onUpload(file)
    } catch (reason) {
      toast.danger("No se pudo subir", {
        description: reason instanceof Error ? reason.message : "Intenta de nuevo.",
        timeout: 4000,
      })
    } finally {
      setPending(false)
      if (inputRef.current) inputRef.current.value = ""
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-medium tabular-nums text-zinc-200">
          {items.length} / {limit} imágenes
        </p>
        <div className="flex items-center gap-2">
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT}
            className="hidden"
            onChange={(event) => void take(event.target.files?.[0])}
          />
          <Button
            variant="secondary"
            isDisabled={full || working}
            onPress={() => inputRef.current?.click()}
          >
            <Plus width={16} height={16} />
            Agregar foto
          </Button>
        </div>
      </div>
      {items.length === 0 ? (
        <div className="flex items-center gap-3 rounded-2xl border border-dashed border-zinc-700 bg-background-tertiary px-4 py-6 text-sm text-zinc-400">
          <span className="grid size-10 place-items-center rounded-xl bg-zinc-900 text-zinc-300">
            <Picture width={18} height={18} />
          </span>
          JPG o PNG, máximo 5 MB. Hasta {limit} fotos.
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
          {items.map((item, index) => (
            <div
              key={item.id}
              className="group relative overflow-hidden rounded-2xl border border-zinc-800/80 bg-background-tertiary"
            >
              <img
                alt={`Foto ${index + 1}`}
                src={item.url}
                className="aspect-square w-full object-cover"
              />
              <button
                type="button"
                className="absolute right-2 top-2 grid size-9 place-items-center rounded-full bg-zinc-950/80 text-zinc-100 opacity-100 transition hover:bg-danger/90 sm:opacity-0 sm:group-hover:opacity-100"
                disabled={working}
                onClick={() => {
                  void (async () => {
                    setPending(true)
                    try {
                      await onRemove(item, index)
                    } catch (reason) {
                      toast.danger("No se pudo eliminar", {
                        description:
                          reason instanceof Error ? reason.message : "Intenta de nuevo.",
                        timeout: 4000,
                      })
                    } finally {
                      setPending(false)
                    }
                  })()
                }}
              >
                <TrashBin width={16} height={16} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
