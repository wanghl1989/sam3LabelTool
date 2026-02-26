/**
 * SAM3 State Store - Global state for SAM3 operations
 */

import { defineStore } from 'pinia'

export const useSAM3Store = defineStore('sam3', {
  state: () => ({
    loading: false,
    error: null as string | null,
    propagating: false,
    propagationProgress: 0,
    extractionProgress: 0,
    extractionCurrent: 0,
    extractionTotal: 0,
  }),

  actions: {
    setLoading(value: boolean) {
      this.loading = value
    },

    setError(err: string | null) {
      this.error = err
    },

    setPropagating(value: boolean) {
      this.propagating = value
    },

    setPropagationProgress(value: number) {
      this.propagationProgress = value
    },

    setExtractionProgress(progress: number, current: number, total: number) {
      this.extractionProgress = progress
      this.extractionCurrent = current
      this.extractionTotal = total
    },

    resetExtraction() {
      this.extractionProgress = 0
      this.extractionCurrent = 0
      this.extractionTotal = 0
    },

    reset() {
      this.loading = false
      this.error = null
      this.propagating = false
      this.propagationProgress = 0
      this.resetExtraction()
    },
  },
})
