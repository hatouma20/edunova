<script setup lang="ts">
import type { Piece } from '../lib/richtext'

defineProps<{ pieces: Piece[] }>()
</script>

<template>
  <template v-for="(piece, index) in pieces" :key="index">
    <strong v-if="piece.kind === 'bold'">{{ piece.text }}</strong>
    <em v-else-if="piece.kind === 'italic'">{{ piece.text }}</em>
    <template v-else>{{ piece.text }}</template>
  </template>
</template>
