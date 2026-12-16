<script setup>
import { provide, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import MainLayout from './layouts/MainLayout.vue'
import { useToast } from 'primevue';
import clockApi from './utils/api/clock'
import joBApi from './utils/api/jobs'
import clientApi from './utils/api/clients'
import LoadingDialog from './components/LoadingDialog.vue';
import { authState } from './utils/auth';

const route = useRoute()

// notifications
const toast = useToast()

const icons = {
  success: {
    key: 'successIcon',
    icon: 'pi pi-check'
  },
  error: {
    key: 'errorIcon',
    icon: 'pi pi-times'
  },
  info: {
    key: 'infoIcon',
    icon: 'pi pi-info'
  },
  warn: { 
    key: 'warnIcon',
    icon: 'pi pi-exclamation-triangle'
  }
}

const loading = ref(false)
const setLoading = (bool) => {
  loading.value = bool
}

provide('loading', {
  setLoading
})

const notify = (message, severity='success') => {

  toast.add({
    severity: severity,
    summary: 'Notification',
    detail: message,
    life: 3000,
    closable: true,
    [icons[severity]['key']]: icons[severity]['icon']
  })
}

provide('toaster', { notify })

// clocked-in
const isClockedIn = ref(false)
const jobWorking = ref('')
const openEntryId = ref(null)
const startTime = ref(null)

const setClockedStatus = (bool) => {
  isClockedIn.value = bool
}

const setJobWorking = (jobName) => {
  jobWorking.value = jobName
}

const setOpenEntryId = (id) => {
  openEntryId.value = id
}

const setStartTime = (date) => {
  startTime.value = date
}

provide('clocked-status', {
  isClockedIn,
  setClockedStatus,
  jobWorking,
  setJobWorking,
  openEntryId,
  setOpenEntryId,
  startTime,
  setStartTime
})

// options for select elements
const clientOptions = ref([])
const jobOptions = ref([])

provide('options-store', {
  jobOptions,
  clientOptions
})

// Startup data needs a session: load it once logged in, clear it on logout.
const loadStartupData = () => {
  clockApi.checkForOpenEntry()
    .then(res => {
      if(res.time_entry) {
        const tm = res.time_entry
        setJobWorking(tm.job_name)
        setOpenEntryId(tm.id)
        setStartTime(tm.start_time)
        setClockedStatus(true)
      }
    })

  joBApi.getJobOptions()
    .then(res => jobOptions.value = res.options)
    .catch(err => notify(`There has been a problem: ${err}`, 'error'))

  clientApi.getClientOptions()
    .then(res => clientOptions.value = res.options)
    .catch(err => notify(`There has been a problem: ${err}`, 'error'))
}

const clearStartupData = () => {
  setClockedStatus(false)
  setJobWorking('')
  setOpenEntryId(null)
  setStartTime(null)
  jobOptions.value = []
  clientOptions.value = []
}

watch(() => authState.user?.email, (email) => {
  if (email) loadStartupData()
  else clearStartupData()
}, { immediate: true })

</script>

<template>
  <!-- the login page renders without the toolbar/nav -->
  <div v-if="route.meta.public" class="container">
    <RouterView />
  </div>
  <MainLayout v-else>
    <div class="container">
      <RouterView />
    </div>
  </MainLayout>
  <Toast />
  <LoadingDialog :loading="loading" />
</template>

<style scoped>

</style>
