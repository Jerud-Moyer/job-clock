<script setup>
import { computed, inject, ref } from 'vue';
import EntryForm from '../forms/EntryForm.vue';
import clockApi from '../../utils/api/clock';
import { invoiceStatusSeverity } from '../../utils/utils';


const { entries, totalHours, tableHeader, forSheets } = defineProps({
    entries: {
        type: Array,
        required: true
   },
   totalHours: {
        type: Number,
        required: true
   },
   tableHeader: {
        type: String,
        default: ''
   },
   forSheets: {
        type: Boolean,
        default: false
   }
})

const emit = defineEmits(['refresh-list', 'show-invoice-form'])

const { notify } = inject('toaster')
const { setLoading } = inject('loading')

const showEntryForm = ref(false)
const selectedEntry = ref({})

const clientForInvoice = computed(() => (
    entries[0]?.client_id || null
))
const showCreateInvoice = computed(() => forSheets && entries.length)
const unbilledCount = computed(() => entries.filter(e => !e.invoice_id).length)

const handleRefreshList = () => {
    showEntryForm.value = false
    emit('refresh-list')
}

const handleInitUpdate = (id) => {
    setLoading(true)
    clockApi.getEntryById(id)
        .then(res => {
            const entry = res.time_entry
            if (entry) {
                selectedEntry.value = entry    
                showEntryForm.value = true
            }
        })
        .catch(err => notify(String(err), 'error'))
        .finally(() => setLoading(false))
}

const handleInitCreateInvoice = () => {
    if(!entries.every(e => e.client_id == clientForInvoice.value)) {
        notify('Invoices must have a single Client. Filter by client first.', 'error')
    } else if(!unbilledCount.value) {
        notify('Every entry shown is already on an invoice.', 'warn')
    } else {
        emit('show-invoice-form')
    }
}

</script>

<template>
<div class="">
    <DataTable
        :value="entries"
        :scrollable="true"
        scroll-height="80vh"
        class="w-full rounded-lg"
        data-key="id"
    >
        <template #header>
            <div 
                class="flex flex-row"
                :class="showCreateInvoice ? 'justify-between' : 'justify-start'"
            >
                <p class="text-lg px-6">{{ tableHeader }}</p>
                <div v-if="showCreateInvoice">
                    <Button
                        severity="success"
                        label="Create Invoice"
                        variant="outlined"
                        @click="handleInitCreateInvoice"
                    />
                    <Button
                        class="mx-6"
                        severity="success"
                        label="Export as CSV"
                        variant="outlined"
                    />
                </div>
            </div>
        </template>
        <Column field="client_name" header="Client"/>
        <Column field="job_name" header="Job"/>
        <Column field="notes" header="Notes"/>
        <Column field="start_time" header="Started"/>
        <Column field="end_time" header="Finished"/>
        <Column field="duration" header="Duration"/>
        <Column header="Invoice">
            <template #body="{ data }">
                <Tag
                    v-if="data.invoice_id"
                    :value="data.invoice_number || 'draft'"
                    :severity="invoiceStatusSeverity[data.invoice_status]"
                />
                <span v-else class="text-xs text-surface-400">unbilled</span>
            </template>
        </Column>
        <Column header="Update" class="text-center">
            <template #body="slotProps">
                <Button 
                    v-if="!slotProps.data.locked"
                    severity="primary" 
                    text 
                    rounded
                    icon="pi pi-pencil"
                    @click="handleInitUpdate(slotProps.data.id)"
                />
                <i
                    v-else
                    class="pi pi-lock text-surface-400"
                    v-tooltip.left="`Billed on ${slotProps.data.invoice_number}; void that invoice to edit`"
                />
            </template>
        </Column>
        <ColumnGroup type="footer">
            <Row>
                <Column footer="Total Hours:" :colspan="5" footerStyle="text-align:right"/>
                <Column :footer="totalHours" :colspan="3" />
            </Row>
        </ColumnGroup>
    </DataTable>
    <Dialog
        v-model:visible="showEntryForm"
        header="Update Time Entry"
        modal
        close-on-escape
    >
        <EntryForm 
            :entry="selectedEntry"
            @action-canceled="() => showEntryForm = false"
            @action-succeeded="handleRefreshList"  
        />
    </Dialog>
</div>
</template>

<style>

</style>