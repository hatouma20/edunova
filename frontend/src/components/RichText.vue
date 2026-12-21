<script setup lang="ts">
import { computed } from 'vue'
import { parseRich } from '../lib/richtext'
import FigureView from './FigureView.vue'
import MathView from './MathView.vue'
import RichInline from './RichInline.vue'

const props = defineProps<{ text: string; courseId?: string; imagePath?: string; small?: boolean }>()
const blocks = computed(() => parseRich(props.text))
/** Images d'un cours, ou d'une série sans cours (`imagePath`, selon qui lit). */
const source = (id: string) => `${props.imagePath ?? `/api/v1/courses/${props.courseId}/images`}/${id}`
</script>

<template>
  <!-- Aucun HTML saisi n'est interprété : le texte est lu par `parseRich`, puis affiché par Vue. -->
  <div class="flex flex-col gap-4 text-slate-800" :class="small ? 'text-sm leading-6' : 'text-lg leading-8'">
    <template v-for="(block, index) in blocks" :key="index">
      <p v-if="block.kind === 'p'" dir="auto">
        <template v-for="(line, row) in block.lines" :key="row"><br v-if="row" /><RichInline :pieces="line" /></template>
      </p>
      <h2 v-else-if="block.kind === 'h' && block.level === 2" class="mt-2 text-2xl font-extrabold text-slate-900" dir="auto"><RichInline :pieces="block.pieces" /></h2>
      <h3 v-else-if="block.kind === 'h'" class="mt-1 text-xl font-bold text-slate-900" dir="auto"><RichInline :pieces="block.pieces" /></h3>
      <component :is="block.ordered ? 'ol' : 'ul'" v-else-if="block.kind === 'list'" class="ps-6" :class="block.ordered ? 'list-decimal' : 'list-disc'" dir="auto">
        <li v-for="(item, row) in block.items" :key="row"><RichInline :pieces="item" /></li>
      </component>
      <div v-else-if="block.kind === 'table'" class="overflow-x-auto" dir="auto">
        <table class="w-full border-collapse text-start">
          <tbody>
            <tr v-for="(row, r) in block.rows" :key="r" :class="r === 0 && block.rows.length > 1 ? 'bg-slate-50 font-semibold' : ''">
              <td v-for="(cell, c) in row" :key="c" class="border border-slate-200 px-3 py-2"><RichInline :pieces="cell" /></td>
            </tr>
          </tbody>
        </table>
      </div>
      <aside v-else-if="block.kind === 'quote'" class="rounded-xl border-s-4 border-indigo-500 bg-indigo-50 px-4 py-3 text-indigo-950" dir="auto" data-test="callout">
        <RichText :text="block.text" :course-id="courseId" :image-path="imagePath" :small="small" />
      </aside>
      <MathView v-else-if="block.kind === 'equation'" :latex="block.latex" display />
      <FigureView v-else-if="block.kind === 'fig'" :name="block.name" :query="block.query" :alt="block.alt" />
      <img v-else-if="block.kind === 'img' && (courseId || imagePath)" :src="source(block.id)" :alt="block.alt" loading="lazy" class="h-auto max-w-full self-center rounded-xl border border-slate-200" />
    </template>
  </div>
</template>
