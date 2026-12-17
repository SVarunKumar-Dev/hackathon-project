import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/client'
import { fakeClient, llmConfig } from '../test/fixtures'
import { LlmSettings } from './LlmSettings'

const DUMMY_KEY = 'sk-dummy-not-a-real-key-123'

function setup(client = fakeClient()) {
  const onAuthError = vi.fn()
  render(<LlmSettings token="admin" client={client} onAuthError={onAuthError} />)
  return { onAuthError }
}

describe('LlmSettings', () => {
  it('shows the active provider and models, never a key', async () => {
    setup()
    const active = await screen.findByTestId('llm-active')
    await waitFor(() => expect(active).toHaveTextContent('OpenAI'))
    expect(active).toHaveTextContent('gpt-6-luna')
    expect(active).toHaveTextContent('key from server .env')
  })

  it('sends the pasted key once, clears the field and never displays it', async () => {
    const setLlmConfig = vi.fn().mockResolvedValue({
      ...llmConfig,
      provider: 'anthropic',
      classifierModel: 'claude-haiku-5-5',
      chatModel: 'claude-sonnet-5-5',
      source: 'dashboard',
    })
    setup(fakeClient({ setLlmConfig }))
    const user = userEvent.setup()
    await screen.findByText(/gpt-6-luna/)

    await user.selectOptions(screen.getByLabelText('Provider'), 'anthropic')
    const keyInput = screen.getByLabelText('API key')
    expect(keyInput).toHaveAttribute('type', 'password')
    await user.type(keyInput, DUMMY_KEY)
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(setLlmConfig).toHaveBeenCalledWith('admin', {
      provider: 'anthropic',
      apiKey: DUMMY_KEY,
    })
    expect(await screen.findByRole('status')).toHaveTextContent('Switched to Anthropic')
    expect(screen.getByLabelText('API key')).toHaveValue('')
    expect(document.body.textContent).not.toContain(DUMMY_KEY)
    expect(screen.getByTestId('llm-active')).toHaveTextContent('key set from dashboard')
  })

  it('local Ollama hides the key field and sends no key', async () => {
    const setLlmConfig = vi.fn().mockResolvedValue({
      ...llmConfig,
      provider: 'ollama',
      classifierModel: 'llama3.1:8b',
      chatModel: 'llama3.1:8b',
      keyConfigured: false,
    })
    setup(fakeClient({ setLlmConfig }))
    const user = userEvent.setup()
    await screen.findByText(/gpt-6-luna/)

    await user.selectOptions(screen.getByLabelText('Provider'), 'ollama')
    expect(screen.queryByLabelText('API key')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(setLlmConfig).toHaveBeenCalledWith('admin', { provider: 'ollama' })
    expect(await screen.findByTestId('llm-active')).toHaveTextContent('no key needed')
  })

  it('a rejected key shows the error, clears the field and keeps the old setup', async () => {
    const setLlmConfig = vi
      .fn()
      .mockRejectedValue(
        new ApiError('unknown', 'The provider rejected the key.', 400, 'LLM_CHECK_FAILED'),
      )
    setup(fakeClient({ setLlmConfig }))
    const user = userEvent.setup()
    await screen.findByText(/gpt-6-luna/)

    await user.type(screen.getByLabelText('API key'), DUMMY_KEY)
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('rejected the key')
    expect(screen.getByLabelText('API key')).toHaveValue('')
    expect(screen.getByTestId('llm-active')).toHaveTextContent('OpenAI')
    expect(document.body.textContent).not.toContain(DUMMY_KEY)
  })

  it('401 while loading signs out', async () => {
    const { onAuthError } = setup(
      fakeClient({
        getLlmConfig: async () => {
          throw new ApiError('unauthorized', 'no', 401)
        },
      }),
    )
    await waitFor(() => expect(onAuthError).toHaveBeenCalledWith('unauthorized'))
  })

  it('never stores the key in browser storage', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem')
    setup()
    const user = userEvent.setup()
    await screen.findByText(/gpt-6-luna/)
    await user.type(screen.getByLabelText('API key'), DUMMY_KEY)
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await screen.findByRole('status')
    expect(setItem).not.toHaveBeenCalled()
  })
})
