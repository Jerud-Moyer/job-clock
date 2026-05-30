<script setup>
import { reactive, ref } from 'vue';
import FilteredEntriesForm from '../components/forms/FilterEntriesForm.vue'
import clockApi from '../utils/api/clock'
import EntryList from '../components/lists/EntryList.vue';

const tabsValue = ref('0')
const entries = ref([])
const totalHours = ref(null)
const lastSearch = ref(null)
const showInvoiceForm = ref(false)

const invoiceData = reactive({
    start_time: null,
    end_time: null,
    client_id: null,
    job_id: null
})

const handleGetFilteredEntries = (filterData) => {
    console.log('We geeting filterdata ?? ', filterData)
    Object.keys(invoiceData).forEach(k => {
        if(filterData[k]) {
            invoiceData[k] = filterData[k]
        }
    })

    clockApi.getFilteredEntries(filterData)
        .then(({ time_entries, total_hours }) => {
            entries.value = time_entries
            totalHours.value = total_hours.slice(0, total_hours.indexOf('.'))
            lastSearch.value = filterData
        })
}

const handleShowInvoiceForm = () => {
    showInvoiceForm.value = true
}

const refreshSearch = () => {
    if(lastSearch.value) {
        handleGetFilteredEntries(lastSearch.value)
    }
}
</script>

<template>
<div class="flex flex-col justify-center w-full">
    <p class="text-3xl text-left px-6 mb-6">Time Sheets & Invoices</p>
    <Tabs v-model:value="tabsValue" class="rounded-lg w-full">
        <TabList>
            <tab value="0">Time Sheet</tab>
            <tab value="1">Invoice List</tab>
            <tab value="2">Manage Invoice</tab>
        </TabList>
        <TabPanels>
            <TabPanel value="0">
                <FilteredEntriesForm 
                    @get-filtered-entries="(payload) => handleGetFilteredEntries(payload)"
                    class="mb-10"
                />
                <EntryList
                    table-header="Time Entries"
                    :entries="entries"
                    :total-hours="totalHours"
                    :for-sheets="true"
                    @refresh-list="refreshSearch"
                    @show-invoice-form="handleShowInvoiceForm"
                />
                <Dialog
                    v-model:visible="showInvoiceForm"
                    header="Make an Invoice"
                    modal
                    close-on-escape
                >
                    <InvoiceForm :sheetData="invoiceData"/>
                </Dialog>
            </TabPanel>
            <TabPanel value="1" class="flex w-full">
                <div class="flex w-full">
                    <p class="text-2xl">WAIT</p>
                </div>
            </TabPanel>
            <TabPanel value="2">
                <p class="text-2xl">WUT</p>
            </TabPanel>
        </TabPanels>
    </Tabs>
</div>
</template>

<style>

</style>