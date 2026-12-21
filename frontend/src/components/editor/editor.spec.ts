import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createAppI18n } from '../../i18n'
import FigureDialog from './FigureDialog.vue'
import FormulaDialog from './FormulaDialog.vue'
import InlineEditor from './InlineEditor.vue'
import RichEditor from './RichEditor.vue'

const plugins = [createAppI18n('fr')]
const editor = (modelValue: string) => mount(RichEditor, { props: { modelValue }, global: { plugins }, attachTo: document.body })

describe('éditeur visuel', () => {
  it('montre le gras, les listes et les formules sans aucun symbole de balisage', async () => {
    const wrapper = editor('## Titre\n\nUn **mot** important et $x^2$.\n\n- un\n- deux')
    await flushPromises()
    const shown = wrapper.get('[data-test="editor-body"]').text()
    expect(shown).not.toMatch(/\*\*|\$|##/)
    expect(wrapper.get('[data-test="editor-body"] b').text()).toBe('mot')
    expect(wrapper.findAll('[data-latex]')).toHaveLength(1)
    expect(wrapper.findAll('li')).toHaveLength(2)
    wrapper.unmount()
  })

  it('relit une saisie en balisage', async () => {
    const wrapper = mount(InlineEditor, { props: { modelValue: 'Un **mot**' }, global: { plugins }, attachTo: document.body })
    const field = wrapper.get('[data-test="inline-editor"]')
    field.element.append(document.createTextNode(' de plus'))
    await field.trigger('input')
    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual(['Un **mot** de plus'])
    wrapper.unmount()
  })

  it('les boutons ajoutent un titre, une liste, un tableau et un encadré', async () => {
    const wrapper = editor('')
    await wrapper.get('[data-test="tool-h2"]').trigger('click')
    await wrapper.get('[data-test="tool-ul"]').trigger('click')
    await wrapper.get('[data-test="tool-table"]').trigger('click')
    await wrapper.get('[data-test="tool-callout"]').trigger('click')
    await wrapper.get('[data-test="callout-theorem"]').trigger('click')
    const kinds = wrapper.findAll('[data-test^="block-"]').map((b) => b.attributes('data-test'))
    expect(kinds).toEqual(expect.arrayContaining(['block-h', 'block-ul', 'block-table', 'block-callout']))
    const saved = wrapper.emitted('update:modelValue')?.at(-1)?.[0] as string
    expect(saved).toContain('> **Théorème :**')
    wrapper.unmount()
  })

  it('le mode code reste disponible pour les connaisseurs', async () => {
    const wrapper = editor('Un **mot**')
    await wrapper.get('[data-test="tool-mode"]').trigger('click')
    const code = wrapper.get('[data-test="editor-code"]')
    expect((code.element as HTMLTextAreaElement).value).toBe('Un **mot**')
    await code.setValue('Autre texte')
    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual(['Autre texte'])
    wrapper.unmount()
  })
})

describe('formule sans code', () => {
  it('se tape comme sur une calculatrice et s\'enregistre en formule', async () => {
    const wrapper = mount(FormulaDialog, { global: { plugins } })
    await wrapper.get('[data-test="formula-input"]').setValue('(x+1)/(x-2)')
    await wrapper.get('[data-test="formula-confirm"]').trigger('click')
    expect(wrapper.emitted('confirm')?.[0]).toEqual(['\\dfrac{x+1}{x-2}'])
  })

  it('rouvre une formule existante sous sa forme simple', () => {
    const wrapper = mount(FormulaDialog, { props: { latex: '\\dfrac{x+1}{x-2}' }, global: { plugins } })
    expect((wrapper.get('[data-test="formula-input"]').element as HTMLInputElement).value).toBe('(x+1)/(x-2)')
  })

  it('garde le code d\'une formule trop avancée', () => {
    const wrapper = mount(FormulaDialog, { props: { latex: '\\mathcal{L}(f)' }, global: { plugins } })
    expect((wrapper.get('[data-test="formula-input"]').element as HTMLTextAreaElement).value).toBe('\\mathcal{L}(f)')
  })
})

describe('outil figure', () => {
  it('propose chaque type, dessine l\'aperçu et écrit l\'appel de figure', async () => {
    const wrapper = mount(FigureDialog, { global: { plugins } })
    await wrapper.get('[data-test="figure-type-right-triangle"]').trigger('click')
    const sides = wrapper.findAll('[data-test="figure-form"] input[placeholder="5 cm"]')
    await sides[0]?.setValue('3 cm')
    await sides[1]?.setValue('4 cm')
    expect(wrapper.find('[data-test="figure-preview"] svg').exists()).toBe(true)
    await wrapper.get('[data-test="figure-confirm"]').trigger('click')
    expect(wrapper.emitted('confirm')?.[0]).toEqual([{ name: 'right-triangle', query: 'ab=3 cm&ac=4 cm', alt: '' }])
  })

  it('rouvre une figure existante pour la modifier', () => {
    const wrapper = mount(FigureDialog, { props: { figure: { name: 'triangle', query: 'p=A,B,C&ab=5', alt: 'Mon triangle' } }, global: { plugins } })
    expect((wrapper.findAll('[data-test="figure-form"] input[placeholder="5 cm"]')[0]?.element as HTMLInputElement).value).toBe('5')
    expect(wrapper.find('[data-test="figure-back"]').exists()).toBe(false)
  })
})
