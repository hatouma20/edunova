import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import RichText from '../components/RichText.vue'
import { hasMarkup, parseInline, parseRich } from './richtext'

const ID = '123e4567-e89b-42d3-a456-426614174000'

describe('rich lesson text', () => {
  it('reads headings, lists, tables, images and keeps plain lines as they were', () => {
    const blocks = parseRich(`## Les fractions\n\nPremière ligne\nDeuxième ligne\n\n- un\n- deux\n\n1. a\n2. b\n\n| Fraction | Valeur |\n| 1/2 | 0,5 |\n\n![schéma](img:${ID})`)
    expect(blocks.map((block) => block.kind)).toEqual(['h', 'p', 'list', 'list', 'table', 'img'])
    expect(blocks[1]).toMatchObject({ kind: 'p' })
    expect((blocks[1] as { lines: unknown[] }).lines).toHaveLength(2)
    expect(blocks[2]).toMatchObject({ ordered: false })
    expect((blocks[2] as { items: unknown[] }).items).toHaveLength(2)
    expect(blocks[3]).toMatchObject({ ordered: true })
    expect((blocks[4] as { rows: unknown[] }).rows).toHaveLength(2)
    expect(blocks[5]).toEqual({ kind: 'img', id: ID, alt: 'schéma' })
  })

  it('reads bold and italic but leaves a product like 3*4 alone', () => {
    expect(parseInline('un **gras** et *italique*').map((piece) => piece.kind)).toEqual(['text', 'bold', 'text', 'italic'])
    const marks = /[\u2066\u2069]/g
    expect(parseInline('3*4 et 5*6').map((piece) => `${piece.kind}:${piece.text.replace(marks, '')}`)).toEqual(['text:3*4 et 5*6'])
    expect(parseInline('2\\*3').map((piece) => piece.text.replace(marks, ''))).toEqual(['2*3'])
  })

  it('detects whether there is anything to preview', () => {
    expect(hasMarkup('Du texte simple.')).toBe(false)
    expect(hasMarkup('Du **gras**')).toBe(true)
    expect(hasMarkup('Intro\n- liste')).toBe(true)
  })

  it('never turns typed HTML into elements and only shows images of the course', () => {
    const wrapper = mount(RichText, {
      props: { courseId: 'c1', text: `<img src=x onerror=alert(1)> <script>alert(1)</script>\n\n![](img:${ID})\n\n![](img:../../etc)` },
    })
    expect(wrapper.html()).not.toContain('<script')
    expect(wrapper.findAll('img')).toHaveLength(1)
    expect(wrapper.get('img').attributes('src')).toBe(`/api/v1/courses/c1/images/${ID}`)
    expect(wrapper.text()).toContain('<script>alert(1)</script>')
  })

  it('draws no image without a course', () => {
    expect(mount(RichText, { props: { text: `![](img:${ID})` } }).find('img').exists()).toBe(false)
  })

  it('reads formulas inline and in display, but not prices', () => {
    const inline = parseInline('Soit $\\frac{a}{b}$ et $x*y$ puis *italique*')
    expect(inline.map((piece) => piece.kind)).toEqual(['text', 'math', 'text', 'math', 'text', 'italic'])
    expect(inline[1]).toEqual({ kind: 'math', text: '\\frac{a}{b}' })
    expect(inline[3]).toEqual({ kind: 'math', text: 'x*y' }) // pas d'italique dans une formule
    expect(parseInline('Il coûte 5$ ou 6$').every((piece) => piece.kind === 'text')).toBe(true)
    expect(parseRich('$$AB=CD$$')).toEqual([{ kind: 'equation', latex: 'AB=CD' }])
    expect(hasMarkup('Soit $x$')).toBe(true)
    expect(hasMarkup('5 $ et 6 $')).toBe(false)
  })

  it('draws formulas with KaTeX as MathML and never as HTML or links', async () => {
    const wrapper = mount(RichText, { props: { courseId: 'c1', text: 'Soit $\\frac{a}{b}$.\n\n$$\\href{javascript:alert(1)}{x}$$' } })
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 50))

    expect(wrapper.find('[data-test="formula"] math').exists()).toBe(true)
    expect(wrapper.find('[data-test="equation"] math').exists()).toBe(true)
    expect(wrapper.find('a').exists()).toBe(false) // trust désactivé : pas de lien
    expect(wrapper.find('[href]').exists()).toBe(false)
  })

  it('groups consecutive quoted lines into one boxed block, for theorems', () => {
    const blocks = parseRich('Avant\n> **Théorème :** une somme\n> $a+b$\nAprès')
    expect(blocks.map((block) => block.kind)).toEqual(['p', 'quote', 'p'])
    expect(blocks[1]).toEqual({ kind: 'quote', text: '**Théorème :** une somme\n$a+b$' })
    expect(hasMarkup('> un théorème')).toBe(true)
  })
})
