import { ArrowUpRight, FileText } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { StatusBadge } from './StatusBadge'
import type { Exam } from '../types/clinical'
import { formatDate, formatDateTime } from '../lib/format'
export function ExamTable({ items, clinician = false }: { items: Exam[]; clinician?: boolean }) {
  const { t, i18n } = useTranslation()
  return (
    <div className="table-scroll" role="region" aria-label={t('examTitle')} tabIndex={0}>
      <table className="responsive-table">
        <caption className="sr-only">{t('examTitle')}</caption>
        <thead>
          <tr>
            {(clinician
              ? [
                  'patientName',
                  'uploadedAt',
                  'patientId',
                  'document',
                  'status',
                  'review',
                  'actions',
                ]
              : ['document', 'date', 'status', 'review', 'actions']
            ).map((k) => (
              <th key={k} scope="col">
                {t(k)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((exam) => (
            <tr key={exam.clinical_test_id}>
              {clinician && (
                <>
                  <td data-label={t('patientName')}>
                    {exam.patient_name || t('patientNameUnavailable')}
                  </td>
                  <td className="date-cell" data-label={t('uploadedAt')}>
                    {formatDateTime(exam.uploaded_at || exam.created_at, i18n.language)}
                  </td>
                  <td className="subtext" data-label={t('patientId')}>
                    {exam.patient_id}
                  </td>
                </>
              )}
              <td>
                <div className="document-cell">
                  <span className="file-icon">
                    <FileText size={19} aria-hidden="true" />
                  </span>
                  <div>
                    <Link
                      className="document-title"
                      to={`/exams/${encodeURIComponent(exam.clinical_test_id)}`}
                    >
                      {exam.title}
                    </Link>
                    <span className="subtext">{t(`type_${exam.test_type}`)}</span>
                  </div>
                </div>
              </td>
              <td className="date-cell" data-label={t('date')}>
                {formatDate(exam.test_date, i18n.language)}
              </td>
              <td data-label={t('status')}>
                <StatusBadge status={exam.status} />
              </td>
              <td data-label={t('review')}>
                <span
                  className={`review-label ${exam.review.status === 'reviewed' ? 'reviewed' : ''}`}
                >
                  {t(`review_${exam.review.status}`)}
                </span>
              </td>
              <td data-label={t('actions')}>
                <Link
                  className={clinician ? 'button secondary' : 'icon-button'}
                  aria-label={`${t(clinician ? 'clinicalWorkTitle' : 'viewExam')}: ${exam.title}`}
                  title={t(clinician ? 'clinicalWorkTitle' : 'viewExam')}
                  to={
                    clinician
                      ? `/exams/${encodeURIComponent(exam.clinical_test_id)}/clinical-review`
                      : `/exams/${encodeURIComponent(exam.clinical_test_id)}`
                  }
                >
                  <ArrowUpRight size={19} aria-hidden="true" />
                  {clinician && t('reviewExam')}
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
