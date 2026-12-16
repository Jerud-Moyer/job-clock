<script setup>
import { computed, inject, onMounted, ref, watch } from 'vue';
import invoiceApi from '../../utils/api/invoices';
import {
    formatDate, formatHours, formatMoney, formatPlainDate, invoiceStatusSeverity
} from '../../utils/utils';

const props = defineProps({
    // bump this from the parent to force a reload
    refreshKey: { type: Number, default: 0 }
})

const emit = defineEmits(['select-invoice'])

const { notify } = inject('toaster')

const invoices = ref([])
const unbilled = ref([])
const statusFilter = ref('open')

const statusOptions = [
    { label: 'Open', value: 'open' },        // draft + issued
    { label: 'Paid', value: 'paid' },
    { label: 'Void', value: 'void' },
    { label: 'All', value: 'all' }
]

const visibleInvoices = computed(() => {
    if (statusFilter.value === 'all') return invoices.value
    if (statusFilter.value === 'open') {
        return invoices.value.filter(i => i.status === 'draft' || i.status === 'issued')
    }
    return invoices.value.filter(i => i.status === statusFilter.value)
})

const outstandingTotal = computed(() => (
    invoices.value
        .filter(i => i.status === 'issued')
        .reduce((sum, i) => sum + i.total_amount, 0)
))

const load = () => {
    invoiceApi.getInvoices()
        .then(json => {
            if (json.error) return notify(json.error, 'error')
            invoices.value = json.invoices
        })
        .catch(() => notify('There was a problem loading invoices.', 'error'))

    invoiceApi.getUnbilledSummary()
        .then(json => {
            if (!json.error) unbilled.value = json.unbilled
        })
}

onMounted(load)
watch(() => props.refreshKey, load)
</script>

<template>
<div class="flex flex-col w-full gap-6">
    <div class="flex flex-row flex-wrap gap-4">
        <div class="bg-surface-900 rounded-lg px-5 py-4 min-w-[200px]">
            <p class="text-xs text-surface-400">Outstanding (issued, unpaid)</p>
            <p class="text-2xl">{{ formatMoney(outstandingTotal) }}</p>
        </div>
        <div
            v-for="row in unbilled"
            :key="row.client_id"
            class="bg-surface-900 rounded-lg px-5 py-4 min-w-[200px]"
        >
            <p class="text-xs text-surface-400">Unbilled · {{ row.client_name }}</p>
            <p class="text-2xl">{{ formatHours(row.hours) }} hrs</p>
            <p class="text-xs text-surface-400">{{ row.entry_count }} entries</p>
        </div>
    </div>

    <DataTable
        :value="visibleInvoices"
        data-key="id"
        class="w-full rounded-lg"
        row-hover
        selection-mode="single"
        @row-click="(e) => emit('select-invoice', e.data.id)"
    >
        <template #header>
            <div class="flex flex-row justify-between items-center">
                <p class="text-lg px-6">Invoices</p>
                <SelectButton
                    v-model="statusFilter"
                    :options="statusOptions"
                    option-label="label"
                    option-value="value"
                    :allow-empty="false"
                />
            </div>
        </template>
        <template #empty>
            <p class="px-6 text-surface-400">No invoices here yet.</p>
        </template>
        <Column header="Number">
            <template #body="{ data }">
                {{ data.number || `Draft #${data.id}` }}
            </template>
        </Column>
        <Column header="Client">
            <template #body="{ data }">{{ data.client.client_name }}</template>
        </Column>
        <Column header="Period">
            <template #body="{ data }">
                {{ formatDate(data.start_date) }} – {{ formatDate(data.end_date) }}
            </template>
        </Column>
        <Column header="Hours" class="text-right">
            <template #body="{ data }">{{ formatHours(data.total_hours) }}</template>
        </Column>
        <Column header="Amount" class="text-right">
            <template #body="{ data }">{{ formatMoney(data.total_amount) }}</template>
        </Column>
        <Column header="Status">
            <template #body="{ data }">
                <Tag :value="data.status" :severity="invoiceStatusSeverity[data.status]" />
            </template>
        </Column>
        <Column header="Issued">
            <template #body="{ data }">{{ formatDate(data.issued_at) }}</template>
        </Column>
        <Column header="Due">
            <template #body="{ data }">{{ formatPlainDate(data.due_date) }}</template>
        </Column>
        <Column header="Paid">
            <template #body="{ data }">{{ formatDate(data.paid_at) }}</template>
        </Column>
    </DataTable>
</div>
</template>
