import type { Submission } from './api'

type PredictionSample = Omit<Submission, 'feature_schema' | 'mode' | 'synthetic'>

// IEEE-CIS competition test records with all supported, available features.
// One record per product. The active bundle computes the resulting risk band.
export const predictionSamples: readonly PredictionSample[] = [
  {
    source_id: '3668280',
    TransactionDT: 18566929,
    TransactionAmt: 30.003,
    ProductCD: 'C',
    card1: 7488, card4: 'mastercard', card6: 'debit',
    P_emaildomain: 'gmail.com', R_emaildomain: 'gmail.com',
    DeviceType: 'desktop', DeviceInfo: 'rv:60.0',
    C1: 1, C2: 1, C3: 0, C5: 0, C6: 1, C7: 1, C9: 0, C11: 1, C13: 1, C14: 1,
    D1: 0, D4: 0, D10: 0, D15: 0, M4: 'M2',
    V12: 0, V56: 1, V70: 0, V83: 1, V91: 0, V94: 1, V187: 1, V201: 1, V258: 1, V283: 1, V307: 0, V317: 0,
    id_01: -10, id_02: 199596, id_05: 0, id_06: 0, id_13: 27, id_19: 410, id_20: 309,
    id_12: 'NotFound', id_15: 'Found', id_16: 'Found', id_28: 'Found', id_29: 'Found',
  },
  {
    source_id: '3668439',
    TransactionDT: 18570022,
    TransactionAmt: 450,
    ProductCD: 'H',
    card1: 11125, card4: 'american express', card6: 'credit', addr1: 264,
    P_emaildomain: 'hotmail.com', R_emaildomain: 'gmail.com',
    DeviceType: 'desktop', DeviceInfo: 'MacOS',
    C1: 3, C2: 6, C3: 1, C5: 0, C6: 3, C7: 0, C9: 0, C11: 3, C13: 5, C14: 2,
    D1: 4, D2: 4, D10: 4, D15: 4,
    V12: 0, V56: 2, V70: 0, V83: 2, V91: 0, V94: 0, V187: 1, V201: 1, V258: 1, V283: 4, V307: 1050, V317: 0,
    id_01: 0, id_02: 95368, id_05: 1, id_06: -5, id_19: 529, id_20: 214,
    id_12: 'Found', id_15: 'Found', id_16: 'Found', id_28: 'Found', id_29: 'Found',
  },
  {
    source_id: '3680216',
    TransactionDT: 18926101,
    TransactionAmt: 175,
    ProductCD: 'R',
    card1: 16956, card4: 'mastercard', card6: 'debit', addr1: 444,
    P_emaildomain: 'gmail.com', R_emaildomain: 'gmail.com',
    DeviceType: 'mobile', DeviceInfo: 'iOS Device',
    C1: 2, C2: 2, C3: 0, C5: 0, C6: 1, C7: 0, C9: 0, C11: 2, C13: 0, C14: 0,
    D1: 0,
    V187: 2, V201: 2, V258: 2, V283: 1, V307: 0, V317: 0,
    id_01: -31, id_02: 274595, id_05: 18, id_06: -56, id_13: 27, id_19: 122, id_20: 484,
    id_12: 'NotFound', id_15: 'Found', id_16: 'Found', id_28: 'Found', id_29: 'Found',
  },
  {
    source_id: '3671738',
    TransactionDT: 18651086,
    TransactionAmt: 400,
    ProductCD: 'S',
    card1: 5629, card4: 'visa', card6: 'debit', addr1: 123,
    R_emaildomain: 'aol.com',
    DeviceType: 'desktop', DeviceInfo: 'Windows',
    C1: 4, C2: 5, C3: 0, C5: 0, C6: 0, C7: 0, C9: 0, C11: 4, C13: 1, C14: 1,
    D1: 0,
    V187: 4, V201: 4, V258: 4, V283: 1, V307: 0, V317: 0,
    id_01: -5, id_02: 834, id_05: 0, id_06: -1, id_13: 52, id_19: 312, id_20: 256,
    id_12: 'NotFound', id_15: 'Found', id_16: 'Found', id_28: 'Found', id_29: 'Found',
  },
  {
    source_id: '3663895',
    TransactionDT: 18415063,
    TransactionAmt: 68.95,
    ProductCD: 'W',
    card1: 6054, card4: 'discover', card6: 'credit', addr1: 220,
    P_emaildomain: 'anonymous.com',
    C1: 6, C2: 6, C3: 0, C5: 1, C6: 4, C7: 0, C9: 3, C11: 2, C13: 13, C14: 4,
    D1: 0, D4: 23, D10: 139, D15: 487, M6: 'F',
    V12: 0, V56: 1, V70: 1, V83: 1, V91: 1, V94: 0, V283: 1, V307: 0, V317: 0,
  },
]

export function sampleSourceId(transactionId: string) {
  return 'sample-' + transactionId
}

export function sampleTransactionId(sourceId: string | undefined) {
  if (sourceId === 'sample-3663836') return '3663836' // Previously saved sample assessments.
  return predictionSamples.find(sample => sampleSourceId(sample.source_id) === sourceId)?.source_id
}
