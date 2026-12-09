import { useQuery } from '@tanstack/react-query'
import { useRuntime } from '../../app/runtime'
import { usePatientScope } from './PatientScope'
import type { ExamFilters } from '../../types/clinical'
export function useExams(filters: ExamFilters = {}) {
  const { source, session, role, mode, canRequest } = useRuntime()
  const { patientId } = usePatientScope()
  const allowed = !session || session.permissions.includes('clinical:read')
  const needsPatient = role === 'patient' && !patientId
  const query = useQuery({
    queryKey: ['exams', role, role === 'clinician' ? session?.resourceId : patientId, filters],
    queryFn: ({ signal }) =>
      role === 'clinician' && mode === 'api'
        ? source!.listForClinician(filters, signal)
        : source!.list(filters, patientId, signal),
    enabled: Boolean(source && !needsPatient && allowed && canRequest),
  })
  return { ...query, needsPatient, allowed }
}
