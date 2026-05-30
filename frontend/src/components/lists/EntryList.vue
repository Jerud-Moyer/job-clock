<script setup>
import { computed, inject, ref } from 'vue';
import EntryForm from '../forms/EntryForm.vue';
import clockApi from '../../utils/api/clock';
import InvoiceForm from '../forms/InvoiceForm.vue';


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
// const showInvoiceForm = ref(false)

const clientForInvoice = computed(() => (
    entries[0]?.client_id || null
))
const showCreateInvoice = computed(() => forSheets && entries.length)

// const sheetData = computed(() => ({
//     start_date
// }))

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
        notify('Invoices must have a single Client', 'error')
    } else {
        console.log('client id => ', clientForInvoice.value)
        console.log('entries => ', entries)
        notify('nice job fucko!', 'info')
        emit('show-invoice-form', )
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
        <Column header="Update" class="text-center">
            <template #body="slotProps">
                <Button 
                    severity="primary" 
                    text 
                    rounded
                    icon="pi pi-pencil"
                    @click="handleInitUpdate(slotProps.data.id)"
                />
            </template>
        </Column>
        <ColumnGroup type="footer">
            <Row>
                <Column footer="Total Hours:" :colspan="5" footerStyle="text-align:right"/>
                <Column :footer="totalHours" :colspan="2" />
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
    <!-- <Dialog
        v-model:visible="showInvoiceForm"
        header="Make an Invoice"
        modal
        close-on-escape
    >
        <p>It's a Invoice man!!!</p>
        <InvoiceForm />
    </Dialog> -->
</div>
</template>

<style>

</style>