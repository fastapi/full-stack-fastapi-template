import { Time } from "@internationalized/date"
import {
  Button,
  Card,
  Checkbox,
  CheckboxGroup,
  Description,
  Input,
  InputGroup,
  Label,
  NumberField,
  Switch,
  TextArea,
  TextField,
  TimeField,
} from "@heroui/react"
import { Comment as MessageCircle, Link as Link2, Smartphone as Phone } from "@gravity-ui/icons"
import { useEffect, useMemo, useState } from "react"

import type { ProviderType } from "@/api"
import { LogoDropZone } from "@/pages/onboarding-dropzone"
import { Select, SelectItem } from "@/ui/controls"

type DayState = {
  id: number
  label: string
  active: boolean
  start: string
  end: string
}

type WizardState = {
  business_name: string
  rfc: string
  address: string
  min_guests: number
  max_guests: number
  whatsapp_phone: string
  contact_phone: string
  show_prices_public: boolean
  max_concurrent_events_per_slot: number
  accepts_cash: boolean
  accepts_transfer: boolean
  transfer_instructions: string
  provider_types: ProviderType[]
  provider_type?: ProviderType
  requires_recipes: boolean
  security_deposit_amount: number
  categories: string[]
  selected_categories: string[]
  days: Array<{ id: number; label: string }>
  public_base_url: string
  slug: string
  slug_error: string
}

const STEPS = [
  { id: 1, title: "Tu marca" },
  { id: 2, title: "Cómo atiendes" },
  { id: 3, title: "Horario y cobro" },
]

const field = { variant: "secondary" as const, fullWidth: true }
const PROVIDER_TYPES: ProviderType[] = [
  "catering",
  "restaurant",
  "event_venue",
  "decoration",
  "furniture_rental",
  "audio_lighting",
  "floral_design",
  "bar_mixology",
  "photo_video",
]
const CAPACITY_PROVIDER_TYPES = new Set<ProviderType>([
  "catering",
  "event_venue",
  "furniture_rental",
  "bar_mixology",
])
const RECIPE_PROVIDER_TYPES = new Set<ProviderType>(["catering", "restaurant"])
const CATEGORY_BY_PROVIDER: Record<ProviderType, string[]> = {
  catering: ["BBQ", "Italiana", "Mariscos", "Mexicana", "Postres", "Sushi", "Taquiza"],
  restaurant: ["BBQ", "Italiana", "Mariscos", "Mexicana", "Postres", "Sushi", "Taquiza"],
  event_venue: ["Terraza al aire libre", "Salón cerrado", "Jardín de eventos", "Hacienda / Quinta", "Rooftop"],
  decoration: ["Decoración temática", "Ambientación de bodas", "Backdrops y arcos", "Mesa de dulces / postres", "Globoflexia"],
  furniture_rental: ["Sillas y mesas", "Salas lounge", "Periqueras", "Carpas y toldos", "Mantelería y loza"],
  audio_lighting: ["Audio e iluminación", "DJ en vivo", "Iluminación arquitectónica", "Pantallas LED / Pista iluminada"],
  floral_design: ["Arreglos florales", "Centros de mesa", "Ramos y boutonnieres", "Instalaciones florales"],
  bar_mixology: ["Barra libre nacional/internacional", "Mixología de autor", "Barra de café / carajillos", "Barras sin alcohol"],
  photo_video: ["Fotografía de evento", "Video cinematográfico", "Cabina fotográfica / 360°", "Dron"],
}
const PROVIDER_LABEL: Record<ProviderType, string> = {
  catering: "Catering y Banquetes",
  restaurant: "Restaurantes y Dark Kitchens",
  event_venue: "Terrazas y Salones de Eventos",
  decoration: "Decoración y Ambientación",
  furniture_rental: "Mobiliario y Carpas",
  audio_lighting: "Audio e Iluminación",
  floral_design: "Floristería",
  bar_mixology: "Barras y Coctelería",
  photo_video: "Fotografía y Video",
}

function clock(value: string): Time {
  const [hour, minute] = value.split(":").map((part) => Number(part))
  return new Time(hour || 0, minute || 0)
}

function formatClock(value: { hour: number; minute: number } | null, fallback: string): string {
  if (!value) return fallback
  return `${String(value.hour).padStart(2, "0")}:${String(value.minute).padStart(2, "0")}`
}

export function OnboardingWizard() {
  const [step, setStep] = useState(1)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const [name, setName] = useState("")
  const [rfc, setRfc] = useState("")
  const [address, setAddress] = useState("")
  const [logo, setLogo] = useState<File | null>(null)
  const [slug, setSlug] = useState("")
  const [slugError, setSlugError] = useState("")
  const [baseUrl, setBaseUrl] = useState("")
  const [categories, setCategories] = useState<string[]>([])
  const [selected, setSelected] = useState<string[]>([])
  const [minGuests, setMinGuests] = useState(20)
  const [maxGuests, setMaxGuests] = useState(300)
  const [whatsapp, setWhatsapp] = useState("")
  const [contact, setContact] = useState("")
  const [samePhone, setSamePhone] = useState(false)
  const [prices, setPrices] = useState(true)
  const [days, setDays] = useState<DayState[]>([])
  const [concurrent, setConcurrent] = useState(1)
  const [payments, setPayments] = useState<string[]>(["cash", "transfer"])
  const [instructions, setInstructions] = useState("")
  const [providerTypes, setProviderTypes] = useState<ProviderType[]>(["catering"])
  const [requiresRecipes, setRequiresRecipes] = useState(true)
  const [depositAmount, setDepositAmount] = useState(0)
  const hasRecipes = providerTypes.some((value) => RECIPE_PROVIDER_TYPES.has(value))
  const hasCapacity = providerTypes.some((value) => CAPACITY_PROVIDER_TYPES.has(value))
  const availableCategories = useMemo(() => {
    const names = new Set<string>()
    for (const item of providerTypes) {
      for (const category of CATEGORY_BY_PROVIDER[item] ?? []) names.add(category)
    }
    return Array.from(names)
  }, [providerTypes])

  useEffect(() => {
    void fetch("/onboarding/state", { credentials: "include" })
      .then(async (response) => {
        if (response.redirected || response.status === 401) {
          window.location.assign("/login")
          return null
        }
        if (!response.ok) return null
        return (await response.json()) as WizardState
      })
      .then((payload) => {
        if (!payload) return
        setName(payload.business_name)
        setRfc(payload.rfc)
        setAddress(payload.address)
        setSlug(payload.slug)
        setSlugError(payload.slug_error)
        setBaseUrl(payload.public_base_url)
        setCategories(payload.categories)
        setSelected(payload.selected_categories)
        setMinGuests(payload.min_guests)
        setMaxGuests(payload.max_guests)
        setWhatsapp(payload.whatsapp_phone)
        setContact(payload.contact_phone)
        setPrices(payload.show_prices_public)
        setConcurrent(payload.max_concurrent_events_per_slot)
        setInstructions(payload.transfer_instructions)
        const loadedProviderTypes = payload.provider_types?.length
          ? payload.provider_types
          : [payload.provider_type ?? "catering"]
        setProviderTypes(loadedProviderTypes)
        setRequiresRecipes(payload.requires_recipes)
        setDepositAmount(payload.security_deposit_amount || 0)
        setPayments([
          ...(payload.accepts_cash ? ["cash"] : []),
          ...(payload.accepts_transfer ? ["transfer"] : []),
        ])
        setDays(
          payload.days.map((day) => ({
            ...day,
            active: false,
            start: "10:00",
            end: "18:00",
          })),
        )
      })
  }, [])

  useEffect(() => {
    setSelected((current) => current.filter((item) => availableCategories.includes(item)))
  }, [availableCategories])

  useEffect(() => {
    if (!hasRecipes) {
      setRequiresRecipes(false)
      return
    }
    if (!requiresRecipes) setRequiresRecipes(true)
  }, [hasRecipes])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({
        business_name: name,
        response_format: "json",
      })
      void fetch(`/onboarding/slug?${params.toString()}`, { credentials: "include" })
        .then(async (response) => {
          if (!response.ok) return null
          return (await response.json()) as { slug: string; error: string }
        })
        .then((payload) => {
          if (!payload) return
          setSlug(payload.slug)
          setSlugError(payload.error)
        })
    }, 300)
    return () => window.clearTimeout(timer)
  }, [name])

  function applyMonday() {
    const monday = days.find((day) => day.id === 0)
    if (!monday) return
    setDays((current) =>
      current.map((day) => ({
        ...day,
        active: true,
        start: monday.start,
        end: monday.end,
      })),
    )
  }

  async function finish() {
    setBusy(true)
    setError("")
    const body = new FormData()
    body.set("business_name", name)
    body.set("rfc", rfc)
    body.set("address", address)
    body.set("min_guests", String(hasCapacity ? minGuests : 1))
    body.set("max_guests", String(hasCapacity ? maxGuests : 1000))
    body.set("whatsapp_phone", whatsapp)
    body.set("contact_phone", samePhone ? whatsapp : contact)
    body.set("max_concurrent_events_per_slot", String(concurrent))
    body.set("transfer_instructions", instructions)
    for (const providerType of providerTypes) body.append("provider_type", providerType)
    if (hasRecipes && requiresRecipes) body.set("requires_recipes", "on")
    body.set("security_deposit_amount", String(depositAmount || 0))
    if (prices) body.set("show_prices_public", "on")
    if (payments.includes("cash")) body.set("accepts_cash", "on")
    if (payments.includes("transfer")) body.set("accepts_transfer", "on")
    for (const category of selected.filter((item) => availableCategories.includes(item))) {
      body.append("category", category)
    }
    for (const day of days) {
      if (!day.active) continue
      body.set(`day_${day.id}`, "on")
      body.set(`start_${day.id}`, day.start)
      body.set(`end_${day.id}`, day.end)
    }
    if (logo) body.set("logo", logo)
    const response = await fetch("/onboarding/complete", {
      method: "POST",
      body,
      credentials: "include",
      headers: { Accept: "application/json" },
    })
    const payload = (await response.json()) as { detail?: string; redirect?: string }
    setBusy(false)
    if (!response.ok) {
      setError(payload.detail || "Revisa el formulario")
      return
    }
    window.location.assign(payload.redirect || "/dashboard")
  }

  const preview = slugError || `Tu micro-landing: ${baseUrl}/c/${slug}`

  return (
    <main className="mx-auto flex min-h-screen w-[70%] flex-col gap-6 bg-background px-4 py-10 text-zinc-100">
      <header className="flex flex-col gap-4">
        <img
          src={`${import.meta.env.BASE_URL}assets/images/ibistro-logo.png`}
          alt="iBistro"
          className="h-10 w-auto max-w-[180px] object-contain object-left"
        />
        <h1 className="text-5xl font-bold leading-none">Configura tu negocio</h1>
        <ol className="grid gap-2 sm:grid-cols-3">
          {STEPS.map((item) => (
            <li
              key={item.id}
              className={`rounded-xl border px-3 py-2 text-sm ${
                step === item.id
                  ? "border-accent bg-accent/10 text-accent"
                  : "border-zinc-700 text-zinc-400"
              }`}
            >
              {item.id}. {item.title}
            </li>
          ))}
        </ol>
        {error ? (
          <p className="rounded-lg border border-red-500 px-3 py-2 text-red-300">{error}</p>
        ) : null}
      </header>

      {step === 1 ? (
        <Card>
          <Card.Header>
            <Card.Title>Tu marca</Card.Title>
          </Card.Header>
          <Card.Content className="flex flex-col gap-6">
            <TextField {...field} value={name} onChange={setName}>
              <Label>Nombre del negocio</Label>
              <Input {...field} />
              <Description className={slugError ? "text-red-400" : undefined}>
                <span className="inline-flex items-center gap-2">
                  <Link2 className="size-4" />
                  {preview}
                </span>
              </Description>
            </TextField>
            <TextField
              {...field}
              value={rfc}
              onChange={(value) => setRfc(value.toUpperCase())}
            >
              <Label>RFC</Label>
              <Input {...field} placeholder="XAXX010101000" />
            </TextField>
            <TextField {...field} value={address} onChange={setAddress}>
              <Label>Dirección</Label>
              <TextArea {...field} rows={2} />
            </TextField>
            <LogoDropZone file={logo} onFile={setLogo} />
          </Card.Content>
        </Card>
      ) : null}

      {step === 2 ? (
        <div className="flex flex-col gap-6">
          <Card>
            <Card.Header>
              <Card.Title>Cómo atiendes</Card.Title>
            </Card.Header>
            <Card.Content className="flex flex-col gap-5">
              <Select
                label="Giro del proveedor"
                selectionMode="multiple"
                selectedKeys={providerTypes}
                getKeyLabel={(key) => PROVIDER_LABEL[key as ProviderType] ?? key}
                onSelectionChange={(keys) => {
                  const next = keys.filter((item): item is ProviderType =>
                    PROVIDER_TYPES.includes(item as ProviderType),
                  )
                  setProviderTypes(next.length > 0 ? next : ["catering"])
                }}
              >
                {PROVIDER_TYPES.map((item) => (
                  <SelectItem key={item} id={item}>
                    {PROVIDER_LABEL[item]}
                  </SelectItem>
                ))}
              </Select>
              <p className="text-sm text-zinc-400">Selecciona primero tu(s) giro(s); después elige solo categorías aplicables.</p>
              <CheckboxGroup
                variant="secondary"
                value={selected}
                onChange={setSelected}
                className="grid gap-3 sm:grid-cols-2"
              >
                {(availableCategories.length > 0 ? availableCategories : categories).map((category) => (
                  <Checkbox
                    key={category}
                    value={category}
                    variant="secondary"
                    className="rounded-xl border border-zinc-700 p-3 data-[selected=true]:border-accent"
                  >
                    <Checkbox.Content>
                      <Checkbox.Control>
                        <Checkbox.Indicator />
                      </Checkbox.Control>
                      {category}
                    </Checkbox.Content>
                  </Checkbox>
                ))}
              </CheckboxGroup>
              {hasRecipes ? (
              <Switch isSelected={requiresRecipes} onChange={setRequiresRecipes}>
                <Switch.Content>
                  <Switch.Control>
                    <Switch.Thumb />
                  </Switch.Control>
                  <span>Mostrar recetas e insumos gastronómicos</span>
                </Switch.Content>
              </Switch>
              ) : null}
              {(providerTypes.includes("event_venue") || providerTypes.includes("furniture_rental")) ? (
                <NumberField {...field} minValue={0} value={depositAmount} onChange={setDepositAmount}>
                  <Label>Depósito en garantía reembolsable (opcional)</Label>
                  <NumberField.Group>
                    <NumberField.Input />
                  </NumberField.Group>
                </NumberField>
              ) : null}
              {providerTypes.includes("event_venue") ? (
                <p className="text-sm text-zinc-400">
                  Este giro mostrará enfoque de aforo, turnos y renta de espacio en la micro-landing.
                </p>
              ) : null}
            </Card.Content>
          </Card>
          <Card>
            <Card.Header>
              <Card.Title>Contacto y visibilidad pública</Card.Title>
            </Card.Header>
            <Card.Content className="flex flex-col gap-6">
              {hasCapacity ? (
              <div className="grid gap-4 sm:grid-cols-2">
                <NumberField
                  {...field}
                  minValue={1}
                  value={minGuests}
                  onChange={(value) => setMinGuests(value)}
                >
                  <Label>Mínimo de invitados</Label>
                  <NumberField.Group>
                    <NumberField.Input />
                  </NumberField.Group>
                </NumberField>
                <NumberField
                  {...field}
                  minValue={1}
                  value={maxGuests}
                  onChange={(value) => setMaxGuests(value)}
                >
                  <Label>Máximo de invitados</Label>
                  <NumberField.Group>
                    <NumberField.Input />
                  </NumberField.Group>
                </NumberField>
              </div>
              ) : null}
              <TextField
                {...field}
                type="tel"
                value={whatsapp}
                onChange={(value) => {
                  setWhatsapp(value)
                  if (samePhone) setContact(value)
                }}
              >
                <Label>WhatsApp</Label>
                <InputGroup {...field}>
                  <InputGroup.Prefix>
                    <MessageCircle className="size-4" />
                  </InputGroup.Prefix>
                  <InputGroup.Input placeholder="+523312345678" />
                </InputGroup>
              </TextField>
              <Checkbox
                variant="secondary"
                isSelected={samePhone}
                onChange={(selectedPhone) => {
                  setSamePhone(selectedPhone)
                  if (selectedPhone) setContact(whatsapp)
                }}
              >
                <Checkbox.Content>
                  <Checkbox.Control>
                    <Checkbox.Indicator />
                  </Checkbox.Control>
                  Usar el mismo número de WhatsApp
                </Checkbox.Content>
              </Checkbox>
              <TextField {...field} type="tel" value={contact} onChange={setContact} isDisabled={samePhone}>
                <Label>Teléfono de contacto</Label>
                <InputGroup {...field}>
                  <InputGroup.Prefix>
                    <Phone className="size-4" />
                  </InputGroup.Prefix>
                  <InputGroup.Input placeholder="+523312345678" />
                </InputGroup>
              </TextField>
              <Switch isSelected={prices} onChange={setPrices}>
                <Switch.Content>
                  <Switch.Control>
                    <Switch.Thumb />
                  </Switch.Control>
                  <span>
                    Mostrar precios en la micro-landing
                    <span className="mt-1 block text-sm text-zinc-400">
                      Los invitados verán el precio de paquetes y extras antes de cotizar.
                    </span>
                  </span>
                </Switch.Content>
              </Switch>
            </Card.Content>
          </Card>
        </div>
      ) : null}

      {step === 3 ? (
        <div className="flex flex-col gap-6">
          <Card>
            <Card.Header className="flex items-center justify-between gap-3">
              <Card.Title>Horarios de atención</Card.Title>
              <Button variant="ghost" onPress={applyMonday}>
                Aplicar horario de Lunes a toda la semana
              </Button>
            </Card.Header>
            <Card.Content className="flex flex-col gap-4">
              {days.map((day) => (
                <div key={day.id} className="grid items-end gap-3 sm:grid-cols-[8rem_1fr_1fr]">
                  <Checkbox
                    variant="secondary"
                    isSelected={day.active}
                    onChange={(active) =>
                      setDays((current) =>
                        current.map((item) => (item.id === day.id ? { ...item, active } : item)),
                      )
                    }
                  >
                    <Checkbox.Content>
                      <Checkbox.Control>
                        <Checkbox.Indicator />
                      </Checkbox.Control>
                      {day.label}
                    </Checkbox.Content>
                  </Checkbox>
                  <TimeField
                    aria-label={`Apertura ${day.label}`}
                    hourCycle={24}
                    granularity="minute"
                    isDisabled={!day.active}
                    value={clock(day.start)}
                    onChange={(value) =>
                      setDays((current) =>
                        current.map((item) =>
                          item.id === day.id
                            ? { ...item, start: formatClock(value, item.start) }
                            : item,
                        ),
                      )
                    }
                  >
                    <Label>Apertura</Label>
                    <TimeField.Group variant="secondary">
                      <TimeField.Input>
                        {(segment) => <TimeField.Segment segment={segment} />}
                      </TimeField.Input>
                    </TimeField.Group>
                  </TimeField>
                  <TimeField
                    aria-label={`Cierre ${day.label}`}
                    hourCycle={24}
                    granularity="minute"
                    isDisabled={!day.active}
                    value={clock(day.end)}
                    onChange={(value) =>
                      setDays((current) =>
                        current.map((item) =>
                          item.id === day.id
                            ? { ...item, end: formatClock(value, item.end) }
                            : item,
                        ),
                      )
                    }
                  >
                    <Label>Cierre</Label>
                    <TimeField.Group variant="secondary">
                      <TimeField.Input>
                        {(segment) => <TimeField.Segment segment={segment} />}
                      </TimeField.Input>
                    </TimeField.Group>
                  </TimeField>
                </div>
              ))}
            </Card.Content>
          </Card>
          <Card>
            <Card.Header>
              <Card.Title>Capacidad y cobro</Card.Title>
            </Card.Header>
            <Card.Content className="flex flex-col gap-6">
              <NumberField
                {...field}
                minValue={1}
                value={concurrent}
                onChange={(value) => setConcurrent(value)}
              >
                <Label>Eventos al mismo tiempo</Label>
                <NumberField.Group>
                  <NumberField.Input />
                </NumberField.Group>
                <Description>Cupo de eventos que puedes atender en el mismo bloque.</Description>
              </NumberField>
              <CheckboxGroup
                variant="secondary"
                value={payments}
                onChange={setPayments}
                className="grid gap-3 sm:grid-cols-2"
              >
                <Checkbox
                  value="cash"
                  variant="secondary"
                  className="rounded-xl border border-zinc-700 p-3 data-[selected=true]:border-accent"
                >
                  <Checkbox.Content>
                    <Checkbox.Control>
                      <Checkbox.Indicator />
                    </Checkbox.Control>
                    <span>
                      Efectivo
                      <span className="block text-sm text-zinc-400">
                        Pago contra entrega o en el evento
                      </span>
                    </span>
                  </Checkbox.Content>
                </Checkbox>
                <Checkbox
                  value="transfer"
                  variant="secondary"
                  className="rounded-xl border border-zinc-700 p-3 data-[selected=true]:border-accent"
                >
                  <Checkbox.Content>
                    <Checkbox.Control>
                      <Checkbox.Indicator />
                    </Checkbox.Control>
                    <span>
                      Transferencia
                      <span className="block text-sm text-zinc-400">Depósito interbancario SPEI</span>
                    </span>
                  </Checkbox.Content>
                </Checkbox>
              </CheckboxGroup>
              {payments.includes("transfer") ? (
                <TextField {...field} value={instructions} onChange={setInstructions}>
                  <Label>CLABE o instrucciones</Label>
                  <TextArea {...field} rows={2} />
                </TextField>
              ) : null}
            </Card.Content>
          </Card>
        </div>
      ) : null}

      <div className="flex justify-between">
        {step > 1 ? (
          <Button variant="outline" onPress={() => setStep((current) => current - 1)}>
            Atrás
          </Button>
        ) : (
          <span />
        )}
        {step < 3 ? (
          <Button variant="primary" onPress={() => setStep((current) => current + 1)}>
            Siguiente
          </Button>
        ) : (
          <Button variant="primary" isDisabled={busy} onPress={() => void finish()}>
            Terminar
          </Button>
        )}
      </div>
    </main>
  )
}
