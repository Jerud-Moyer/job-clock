<script setup>
import { inject, ref } from 'vue';
import invoiceApi from '../../utils/api/invoices';
import { formatDate } from '../../utils/utils';

// Creates a DRAFT invoice. The server attaches every unbilled, closed entry
// for the client inside the period (all jobs, not just the ones filtered on screen).
const props = defineProps({
    clientId: { type: Number, required: true },
    clientName: { type: String, default: '' },
    startDate: { type: String, required: true }, // ISO
    endDate: { type: String, required: true }    // ISO
})

const emit = defineEmits(['created', 'action-canceled'])

const { notify } = inject('toaster')
const { setLoading } = inject('loading')

const detailOptions = [
    { label: 'Summary (one line per job)', value: 'summary' },
    { label: 'Detailed (list each entry)', value: 'detailed' }
]
const detailLevel = ref('summary')
const notes = ref('')

const handleCreate = () => {
    setLoading(true)
    invoiceApi.createDraft({
        client_id: props.clientId,
        start_date: props.startDate,
        end_date: props.endDate,
        notes: notes.value || null,
        detail_level: detailLevel.value
    })
        .then(json => {
            if (json.error) return notify(json.error, 'error')
            notify(`Draft invoice created for ${props.clientName}.`, 'success')
            emit('created', json.invoice)
        })
        .catch(() => notify('There was a problem creating that invoice.', 'error'))
        .finally(() => setLoading(false))
}
</script>

<template>
<div class="flex flex-col p-4 gap-5 min-w-[420px]">
    <div class="flex flex-col gap-1">
        <p class="text-xs text-surface-400">Client</p>
        <p class="text-lg">{{ clientName }}</p>
    </div>
    <div class="flex flex-col gap-1">
        <p class="text-xs text-surface-400">Billing period</p>
        <p>{{ formatDate(startDate) }} – {{ formatDate(endDate) }}</p>
        <p class="text-xs text-surface-400 max-w-sm">
            All unbilled entries for this client in this period are included,
            across every job. You can remove entries from the draft before issuing it.
        </p>
    </div>
    <div class="flex flex-col gap-2">
        <p class="text-xs text-surface-400">Line item detail</p>
        <SelectButton
            v-model="detailLevel"
            :options="detailOptions"
            option-label="label"
            option-value="value"
            :allow-empty="false"
        />
    </div>
    <FloatLabel variant="on">
        <Textarea id="invoice_notes" v-model="notes" rows="3" class="w-full" />
        <label for="invoice_notes">Notes (printed on invoice)</label>
    </FloatLabel>
    <div class="flex flex-row justify-end gap-4">
        <Button
            label="Cancel"
            severity="warn"
            variant="outlined"
            @click="emit('action-canceled')"
        />
        <Button
            label="Create Draft"
            severity="success"
            variant="outlined"
            @click="handleCreate"
        />
    </div>
</div>
</template>
