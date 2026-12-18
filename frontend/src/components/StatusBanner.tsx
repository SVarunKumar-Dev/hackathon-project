import { ApiError } from '../api/client'
import { Icon } from './Icon'

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.kind) {
      case 'network':
        return 'Network error: cannot reach the gateway. Retrying automatically…'
      case 'unavailable':
        return '503 – Gateway dependency unavailable. Retrying automatically…'
      case 'validation':
        return '422 – The gateway rejected the request.'
      case 'unauthorized':
        return '401 – Token rejected.'
      case 'forbidden':
        return '403 – Admin token required.'
      default:
        return 'Unexpected error from the gateway. Retrying automatically…'
    }
  }
  return 'Unexpected error. Retrying automatically…'
}

export function StatusBanner({ error }: { error: unknown }) {
  if (!error) return null
  return (
    <p role="alert" className="banner banner-error with-icon">
      <Icon name="warning" />
      {describeError(error)}
    </p>
  )
}
