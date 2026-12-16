import { afterEach, vi } from 'vitest';
import { useRegistration } from '../../../src/features/registration/useRegistration';
import type { RegistrationApi, RegistrationJob } from '../../../src/api/registration';
const owners: ReturnType<typeof useRegistration>[] = [];
export const makeOwner = (deps: Parameters<typeof useRegistration>[0]) => {
  const owner = useRegistration(deps);
  owners.push(owner);
  return owner;
};
afterEach(() => {
  owners.splice(0).forEach((owner) => owner.dispose());
});
export function apiFixture(): RegistrationApi {
  return {
    metadata: vi.fn(async () => ({
      sources: [],
      registration_drivers: [],
      capabilities: { features: { register: { enabled: true } } },
    })),
    summary: vi.fn(async () => ({
      accounts: 4,
      email_supply: { total: 2, available: 1, used: 1, failed: 0 },
    })),
    jobs: vi.fn(async () => ({
      progress_batch: { batch_id: 'b-1', items: [{ id: '9007199254740993', status: 'running' }] },
    })),
    progress: vi.fn(async (id) => ({ ok: true, job: { id } })),
    create: vi.fn(async () => ({ submitted: 1, jobs: [{ id: '9007199254740993', batch_id: 'b-1' }] })),
    action: vi.fn(async () => ({ ok: true, message: '已受理' })),
    log: vi.fn(async () => ({ job: { id: 1, status: 'running' }, log: 'x' })),
    debug: vi.fn(async () => ({ enabled: false })),
    diagnostics: vi.fn(async () => ({ enabled: false })),
    compare: vi.fn(async () => ({ baseline_job_id: '1', difference_count: 0, differences: [] })),
  };
}

export function launchBatch(api: RegistrationApi, id: string, items: RegistrationJob[]) {
  vi.mocked(api.jobs).mockResolvedValue({ progress_batch: { batch_id: id, items } });
}

export function registrationPageApi() {
  const api = apiFixture();
  vi.mocked(api.metadata).mockResolvedValue({
    sources: [{ value: 'outlook', label: 'Outlook', enabled: true }],
    registration_drivers: [],
    capabilities: { features: { register: { enabled: true } } },
  });
  vi.mocked(api.jobs).mockResolvedValue({ progress_batch: null, progress_batches: [] });
  return api;
}
