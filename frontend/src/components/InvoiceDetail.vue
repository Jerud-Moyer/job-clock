<script setup>
import { computed, inject, ref, watch } from 'vue';
import { useConfirm } from 'primevue/useconfirm';
import invoiceApi from '../utils/api/invoices';
import {
    entryHours, formatDate, formatHours, formatMoney, formatPlainDate,
    invoiceStatusSeverity, toPlainDate
} from '../utils/utils';

const props = defineProps({
    invoiceId: { type: Number, default: null }
})

// 'changed' -> parent refreshes lists; 'deleted' -> parent clears selection
const emit = defineEmits(['changed', 'deleted'])

const { notify } = inject('toaster')
const { setLoading } = inject('loading')
const confirm = useConfirm()

const invoice = ref(null)
const notes = ref('')
const dueDate = ref(null)
const paidDate = ref(new Date())

const detailOptions = [
    { label: 'Summary', value: 'summary' },
    { label: 'Detailed', value: 'detailed' }
]

const isDraft = computed(() => invoice.value?.status === 'draft')
const isIssued = computed(() => invoice.value?.status === 'issued')
const title = computed(() => (
    invoice.value ? (invoice.value.number || `Draft #${invoice.value.id}`) : ''
))
const notesDirty = computed(() => (
    isDraft.value && (
        (notes.value || '') !== (invoice.value.notes || '') ||
        toPlainDate(dueDate.value) !== (invoice.value.due_date || null)
    )
))

const setInvoice = (inv) => {
    invoice.value = inv
    notes.value = inv.notes || ''
    dueDate.value = inv.due_date ? new Date(`${inv.due_date}T00:00:00`) : null
}

const load = () => {
    if (!props.invoiceId) {
        invoice.value = null
        return
    }
    setLoading(true)
    invoiceApi.getInvoice(props.invoiceId)
        .then(json => {
            if (json.error) return notify(json.error, 'error')
            setInvoice(json.invoice)
        })
        .catch(() => notify('There was a problem loading that invoice.', 'error'))
        .finally(() => setLoading(false))
}

watch(() => props.invoiceId, load, { immediate: true })

// Run an API call that returns { invoice } (or { error }), then refresh state.
const run = (promise, successMessage) => {
    setLoading(true)
    return promise
        .then(json => {
            if (json.error) {
                notify(json.error, 'error')
                return false
            }
            if (json.invoice) setInvoice(json.invoice)
            if (successMessage) notify(successMessage, 'success')
            emit('changed')
            return true
        })
        .catch(() => {
            notify('Something went wrong talking to the server.', 'error')
            return false
        })
        .finally(() => setLoading(false))
}

const handleDetailLevel = (value) => {
    run(invoiceApi.updateInvoice(invoice.value.id, { detail_level: value }))
}

const handleSaveDraftFields = () => {
    run(
        invoiceApi.updateInvoice(invoice.value.id, {
            notes: notes.value || null,
            due_date: toPlainDate(dueDate.value)
        }),
        'Draft saved.'
    )
}

const handleRefresh = () => {
    const before = invoice.value.time_entries.length
    run(invoiceApi.refreshDraft(invoice.value.id)).then(ok => {
        if (!ok) return
        const added = invoice.value.time_entries.length - before
        notify(added ? `Added ${added} new entr${added === 1 ? 'y' : 'ies'}.` : 'No new unbilled entries.', 'info')
    })
}

const handleRemoveEntry = (entryId) => {
    run(invoiceApi.removeEntry(invoice.value.id, entryId), 'Entry removed from draft (now unbilled).')
}

const confirmThen = (event, message, acceptLabel, severity, accept) => {
    confirm.require({
        target: event.currentTarget,
        message,
        icon: 'pi pi-exclamation-triangle',
        rejectProps: { label: 'Cancel', severity: 'secondary', outlined: true, class: 'mr-4' },
        acceptProps: { label: acceptLabel, severity, outlined: true },
        accept
    })
}

const handleIssue = (event) => {
    const extra = notesDirty.value ? ' Unsaved notes will be saved first.' : ''
    confirmThen(
        event,
        `Issue this invoice? Its entries will be locked and it gets a permanent number.${extra}`,
        'Issue',
        'success',
        async () => {
            if (notesDirty.value) {
                const saved = await run(invoiceApi.updateInvoice(invoice.value.id, {
                    notes: notes.value || null,
                    due_date: toPlainDate(dueDate.value)
                }))
                if (!saved) return
            }
            const ok = await run(
                invoiceApi.issueInvoice(invoice.value.id, { due_date: toPlainDate(dueDate.value) })
            )
            if (ok) notify(`Issued invoice ${invoice.value.number}.`, 'success')
        }
    )
}

const handleMarkPaid = (event) => {
    confirmThen(event, `Mark ${title.value} as paid on ${paidDate.value.toLocaleDateString()}?`, 'Mark Paid', 'success', () => {
        run(
            invoiceApi.markPaid(invoice.value.id, { paid_at: new Date(paidDate.value).toISOString() }),
            `${title.value} marked paid.`
        )
    })
}

const handleVoid = (event) => {
    confirmThen(
        event,
        'Void this invoice? It stays on record as void, and its entries go back to unbilled.',
        'Void',
        'danger',
        () => run(invoiceApi.voidInvoice(invoice.value.id), `${title.value} voided.`)
    )
}

const handleDelete = (event) => {
    confirmThen(event, 'Delete this draft? Its entries go back to unbilled.', 'Delete', 'danger', () => {
        setLoading(true)
        invoiceApi.deleteDraft(invoice.value.id)
            .then(json => {
                if (json.error) return notify(json.error, 'error')
                notify('Draft deleted.', 'success')
                invoice.value = null
                emit('deleted')
            })
            .catch(() => notify('There was a problem deleting that draft.', 'error'))
            .finally(() => setLoading(false))
    })
}

const openPdf = (download = false) => {
    window.open(invoiceApi.pdfUrl(invoice.value.id, { download }), '_blank')
}
</script>

<template>
<div v-if="!invoice" class="flex flex-col items-center py-16 text-surface-400">
    <i class="pi pi-file text-4xl mb-4" />
    <p>Select an invoice from the Invoice List, or create one from a Time Sheet.</p>
</div>

<div v-else class="flex flex-col gap-6 w-full">
    <!-- Header -->
    <div class="flex flex-row flex-wrap justify-between items-start gap-4 bg-surface-900 rounded-lg p-6">
        <div class="flex flex-col gap-1">
            <div class="flex flex-row items-center gap-3">
                <p class="text-2xl">{{ title }}</p>
                <Tag :value="invoice.status" :severity="invoiceStatusSeverity[invoice.status]" />
            </div>
            <p class="text-lg">{{ invoice.client.client_name }}</p>
            <p class="text-sm text-surface-400">
                {{ formatDate(invoice.start_date) }} – {{ formatDate(invoice.end_date) }}
                <span v-if="invoice.issued_at"> · issued {{ formatDate(invoice.issued_at) }}</span>
                <span v-if="invoice.due_date"> · due {{ formatPlainDate(invoice.due_date) }}</span>
                <span v-if="invoice.paid_at"> · paid {{ formatDate(invoice.paid_at) }}</span>
            </p>
        </div>
        <div class="flex flex-col items-end gap-1">
            <p class="text-3xl">{{ formatMoney(invoice.total_amount) }}</p>
            <p class="text-sm text-surface-400">{{ formatHours(invoice.total_hours) }} hours</p>
        </div>
    </div>

    <!-- Settings + actions -->
    <div class="flex flex-row flex-wrap gap-6 items-end">
        <div class="flex flex-col gap-2">
            <p class="text-xs text-surface-400">PDF line item detail</p>
            <SelectButton
                :model-value="invoice.detail_level"
                :options="detailOptions"
                option-label="label"
                option-value="value"
                :allow-empty="false"
                :disabled="invoice.status === 'void'"
                @update:model-value="handleDetailLevel"
            />
        </div>
        <Button label="View PDF" icon="pi pi-eye" variant="outlined" @click="openPdf(false)" />
        <Button label="Download" icon="pi pi-download" variant="outlined" @click="openPdf(true)" />

        <template v-if="isDraft">
            <Button label="Pull in new entries" icon="pi pi-refresh" variant="outlined" severity="secondary" @click="handleRefresh" />
            <Button label="Issue Invoice" icon="pi pi-send" variant="outlined" severity="success" @click="handleIssue" />
            <Button label="Delete Draft" icon="pi pi-trash" variant="outlined" severity="danger" @click="handleDelete" />
        </template>

        <template v-if="isIssued">
            <FloatLabel variant="on">
                <DatePicker id="paid_date" v-model="paidDate" class="min-w-30" />
                <label for="paid_date">Date paid</label>
            </FloatLabel>
            <Button label="Mark Paid" icon="pi pi-check" variant="outlined" severity="success" @click="handleMarkPaid" />
            <Button label="Void" icon="pi pi-ban" variant="outlined" severity="danger" @click="handleVoid" />
        </template>
    </div>

    <!-- Draft-only fields -->
    <div v-if="isDraft" class="flex flex-row flex-wrap gap-6 items-start">
        <FloatLabel variant="on" class="flex-1 min-w-[300px]">
            <Textarea id="draft_notes" v-model="notes" rows="3" class="w-full" />
            <label for="draft_notes">Notes (printed on invoice)</label>
        </FloatLabel>
        <FloatLabel variant="on">
            <DatePicker id="due_date" v-model="dueDate" show-button-bar class="min-w-30" />
            <label for="due_date">Due date</label>
        </FloatLabel>
        <Button
            label="Save"
            variant="outlined"
            :disabled="!notesDirty"
            @click="handleSaveDraftFields"
        />
    </div>
    <div v-else-if="invoice.notes" class="text-sm">
        <p class="text-xs text-surface-400">Notes</p>
        <p>{{ invoice.notes }}</p>
    </div>

    <!-- Line items -->
    <DataTable :value="invoice.line_items" data-key="job_id" class="w-full rounded-lg">
        <template #header>
            <div class="flex flex-row justify-between items-center">
                <p class="text-lg px-6">Line Items</p>
                <p v-if="isDraft" class="text-xs text-surface-400 px-6">
                    Calculated live at the client's current rate; locked when issued.
                </p>
            </div>
        </template>
        <Column field="description" header="Description" />
        <Column header="Hours" class="text-right">
            <template #body="{ data }">{{ formatHours(data.hours) }}</template>
        </Column>
        <Column header="Rate" class="text-right">
            <template #body="{ data }">{{ formatMoney(data.rate) }}</template>
        </Column>
        <Column header="Amount" class="text-right">
            <template #body="{ data }">{{ formatMoney(data.amount) }}</template>
        </Column>
    </DataTable>

    <!-- Entries -->
    <DataTable :value="invoice.time_entries" data-key="id" class="w-full rounded-lg">
        <template #header>
            <p class="text-lg px-6">Time Entries ({{ invoice.time_entries.length }})</p>
        </template>
        <template #empty>
            <p class="px-6 text-surface-400">
                {{ invoice.status === 'void' ? 'Entries were released when this invoice was voided.' : 'No entries.' }}
            </p>
        </template>
        <Column header="Date">
            <template #body="{ data }">{{ formatDate(data.start_time) }}</template>
        </Column>
        <Column field="job_name" header="Job" />
        <Column field="notes" header="Notes" />
        <Column header="Hours" class="text-right">
            <template #body="{ data }">{{ formatHours(entryHours(data)) }}</template>
        </Column>
        <Column v-if="isDraft" header="Remove" class="text-center">
            <template #body="{ data }">
                <Button
                    icon="pi pi-times"
                    severity="danger"
                    text
                    rounded
                    @click="handleRemoveEntry(data.id)"
                />
            </template>
        </Column>
    </DataTable>

    <ConfirmPopup />
</div>
</template>
