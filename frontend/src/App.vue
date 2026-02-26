<template>
  <div class="flex h-screen w-screen flex-col bg-gray-900 text-white">
    <header class="border-b border-gray-700 bg-gray-800">
      <div class="mx-8">
        <h1 class="text-2xl font-bold text-primary-400">
          SAM3 Video Labeling Tool
        </h1>
      </div>
    </header>

    <main class="flex-1 min-h-0 px-4 py-8 sm:px-6 lg:px-8 overflow-hidden">
      <router-view />
    </main>

    <footer class="border-t border-gray-700 bg-gray-800">
      <div class="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
        <p class="text-center text-sm text-gray-400">Develop by wanghl!!!</p>
      </div>
    </footer>

    <Toaster richColors position="top-right" />
  </div>
</template>

<script setup lang="ts">
import Toaster from "@/components/ui/sonner/Sonner.vue";
import { onMounted } from "vue";

onMounted(() => {
  document.title = "SAM3 Video Labeling Tool";
});
</script>
