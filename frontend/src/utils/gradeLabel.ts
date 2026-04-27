export const gradeLabels: Record<number, string> = {
    1: '中学1年',
    2: '中学2年',
    3: '中学3年',
    4: '高校1年',
    5: '高校2年',
    6: '高校3年',
    7: 'その他',
}

export function getGradeLabel(grade: number): string {
    return gradeLabels[grade] ?? `学年${grade}`
}
