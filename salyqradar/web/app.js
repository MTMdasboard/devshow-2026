"use strict";

const LANG_STORAGE_KEY = "salyqradar_lang";

const I18N = {
  ru: {
    pageTitle: "НалогРадар 2026 (SalyqRadar) — экспресс-аудит выписок под НК РК 2026",
    brandMark: "NR",
    "brand.title": "НалогРадар 2026",
    "brand.badge": "НК РК 2026 · Локально",
    "brand.subtitle": "Экспресс-аудит банковских выписок для ИП и ТОО без передачи данных во внешние облака",
    "lang.switchAria": "Выбор языка интерфейса",
    "btn.resetOverrides": "Сбросить ручные правки",
    "btn.printReport": "Сформировать отчёт (PDF)",
    "intake.aria": "Загрузка выписки и выбор демо-кейса",
    "intake.dropAria": "Перетащите файл выписки или нажмите для выбора",
    "intake.title": "Загрузите банковскую выписку",
    "intake.dragPrefix": "Перетащите файл сюда или",
    "intake.pickFile": "выберите на диске",
    "intake.formatsHtml": "Форматы: <code>.csv</code>, <code>.xlsx</code> (Kaspi / Halyk), <code>.txt</code> (1CClientBankExchange) · до 10 МБ",
    "demo.heading": "Готовые демо-выписки (1 клик)",
    "demo.loading": "Загрузка списка демо-кейсов…",
    "demo.empty": "Демо-выписки не найдены.",
    "server.checking": "Проверка сервера…",
    "server.active": "Сервер активен · лимит {mb} МБ",
    "server.offline": "Сервер недоступен",
    "server.errorPrefix": "Ошибка сервера (код {status}).",
    "loading.demo": "Загрузка демо…",
    "loading.upload": "Разбор файла…",
    "loading.recalc": "Пересчёт…",
    "empty.title": "Готов к проверке выписки под Налоговый кодекс РК 2026",
    "empty.desc":
      "Выберите один из трёх синтетических демо-кейсов выше или загрузите собственную выписку: " +
      "движок за доли секунды рассчитает порог НДС (43 250 000 ₸), риски ст. 286 НК РК и Приказа № 718, " +
      "сравнит режимы СНР и ОУР и позволит вручную уточнять категории операций.",
    "print.headerAria": "Заголовок печатного отчёта",
    "print.title": "НалогРадар 2026 (SalyqRadar) — Управленческий отчёт для бухгалтера",
    "print.subtitle": "Экспресс-аудит банковской выписки по нормам НК РК 2026 и Приказа МФ РК № 718",
    "print.generatedLabel": "Сформировано",
    "print.sourceLabel": "Источник:",
    "print.bankLabel": "Банк / формат:",
    "print.periodLabel": "Период:",
    "print.holderLabel": "Владелец счёта:",
    "print.paramsLabel": "Параметры расчёта:",
    "print.paramsSummary":
      "{entity} · Текущий режим: {regime} · Ставка СНР: {snr} · НДС: {vat} · Неподтв. B2B: {unknown} · Ручных правок: {overrides}",
    "print.vatIncluded": "в том числе (16/116)",
    "print.vatAdded": "сверху (+16%)",
    "print.unknownIncluded": "условно включены",
    "print.unknownExcluded": "исключены (консервативно)",
    "controls.aria": "Параметры налогового расчёта",
    "controls.heading": "Параметры расчёта 2026",
    "controls.entityLabel": "Форма бизнеса",
    "controls.entityIp": "ИП (ИПН 10% / 15% на ОУР)",
    "controls.entityToo": "ТОО (КПН 20% на ОУР)",
    "controls.regimeLabel": "Текущий режим",
    "controls.regimeSnr": "СНР упрощённая декларация",
    "controls.regimeOurNoVat": "ОУР без НДС",
    "controls.regimeOurVat": "ОУР с НДС 16%",
    "controls.snrRateLabel": "Ставка СНР (маслихат):",
    "controls.vatModeLabel": "Модель НДС 16%",
    "controls.vatIncluded": "В том числе (16/116)",
    "controls.vatAdded": "Сверху (+16% к выручке)",
    "controls.includeUnknown": "Условно включать неподтверждённые B2B-расходы в вычеты",
    "kpi.aria": "Сводка денежного потока",
    "kpi.netRevenue": "Чистая выручка",
    "kpi.grossInflow": "Валовый приход: {amount}",
    "kpi.expenses": "Признанные расходы",
    "kpi.txCount": "Операций: {total} · правок: {overrides}",
    "kpi.ownTransfers": "Исключены свои переводы",
    "kpi.ownTransfersSub": "Не учитываются в доходе и налогах",
    "kpi.netCashflow": "Чистый денежный поток",
    "kpi.refunds": "Возвраты клиентам: {amount}",
    "warnings.prefix": "Предупреждения разбора:",
    "holder.binPrefix": "БИН/ИИН",
    "holder.missing": "Владелец счёта не указан в шапке",
    "vat.aria": "Радар порога НДС",
    "vat.heading": "Радар порога НДС (10 000 МРП)",
    "vat.statusOk": "Безопасная зона",
    "vat.statusWarning": "Зона внимания (>=70%)",
    "vat.statusCritical": "Критическое сближение",
    "vat.statusExceeded": "Порог превышен!",
    "vat.accumulatedLabel": "Накопленный оборот",
    "vat.remainingLabel": "Остаток до порога",
    "vat.exceededLabel": "Превышение порога",
    "vat.thresholdLabel": "Порог НДС 2026",
    "vat.progressAria": "Прогресс к порогу НДС",
    "vat.mark70Title": "Зона внимания 70%",
    "vat.mark90Title": "Критическая зона 90%",
    "vat.progressPct": "{pct}% от лимита 10 000 МРП",
    "vat.forecastExceeded": "Дата превышения: {date} · подать заявление до {deadline} (5 раб. дней)",
    "vat.forecastTentative": " (ориентировочно, < 7 дн.)",
    "vat.forecastPace": "Темп {daily}/день · прогноз порога: {date} (через {days} дн.){tentative}",
    "vat.forecastNone": "При текущем темпе порог в ближайшее время не достигается",
    "vat.chartTitle": "Нарастающий оборот по месяцам vs порог 43 250 000 ₸",
    "vat.chartEmpty": "Недостаточно данных о выручке для построения графика.",
    "vat.chartAria": "График нарастающего оборота по месяцам к порогу НДС",
    "vat.chartThreshold": "Порог НДС 43,25 млн ₸",
    "vat.chartTooltip": "{month}: за месяц {monthly}, нарастающим итогом {cumulative}",
    "risks.aria": "Детектор налоговых рисков",
    "risks.heading": "Риск-радар: ст. 286 НК РК и Приказ № 718",
    "risks.noneTitle": "Критических налоговых рисков не выявлено",
    "risks.noneDesc": "Все проверенные операции не нарушают пороги ст. 286 НК РК и Приказа № 718.",
    "risks.showBtn": "Показать ({count})",
    "risks.art286Title": "Вычеты B2B по ст. 286 НК РК",
    "risks.snrAmount": "Закупки на СНР:",
    "risks.snrLoss": "Прямая потеря налога:",
    "risks.unkAmount": "Неподтверждённые B2B:",
    "risks.potentialLoss": "Потенциальный риск:",
    "risks.mixedTitle": "Смешение личных и бизнес-операций",
    "risks.mixedPersonal": "Личные траты со счёта:",
    "risks.mixedP2p": "Нетипичные P2P (для ТОО):",
    "risks.mixedLevel": "Уровень риска:",
    "risks.levelOk": "Нет нарушений",
    "risks.levelWarning": "Требует внимания",
    "risks.levelCritical": "Высокий риск",
    "risks.mobileTitle": "Мобильные переводы от физлиц (Приказ МФ РК № 718)",
    "risks.mobileTriggered": "Превышен критерий 3 мес.",
    "risks.mobileEarly": "Раннее предупреждение (>=70%)",
    "risks.mobileOk": "В пределах нормы",
    "risks.mobileEmpty": "Входящих P2P-переводов от физлиц не обнаружено.",
    "risks.mobileColMonth": "Месяц",
    "risks.mobileColSenders": "Уник. отпр. / 100",
    "risks.mobileColCount": "Переводов",
    "risks.mobileColAmount": "Сумма",
    "risks.mobileColAnon": "Обезлич.",
    "sim.aria": "Симулятор налоговых режимов 2026",
    "sim.heading": "Симулятор режимов 2026: СНР vs ОУР без НДС vs ОУР с НДС 16%",
    "sim.subheading": "Сравнение на реальных операциях выписки",
    "sim.chartTitle": "Сравнение итоговой налоговой нагрузки (₸)",
    "sim.legendAria": "Условные обозначения диаграммы",
    "sim.legendIncome": "КПН / ИПН / СНР",
    "sim.legendVat": "НДС 16% к уплате",
    "sim.legendBest": "Оптимальный режим",
    "sim.badgeOptimal": "Оптимальный",
    "sim.badgeUnavailable": "Недоступен",
    "sim.badgeCurrent": "Текущий",
    "sim.ipRefLabel": "Взносы ИП за себя (справ.):",
    "sim.effectiveRate": "Эффективная ставка:",
    "sim.incomeTaxLabel": "КПН / ИПН / СНР:",
    "sim.vatPayableLabel": "НДС к уплате:",
    "sim.nonDeductibleLabel": "Исключено ст. 286:",
    "sim.svgAria": "Столбчатая диаграмма сравнения налоговой нагрузки режимов",
    "sim.svgTooltip": "{name}: налог на доход {income}, НДС {vat}, всего {total}",
    "sim.svgBestMark": "★ лучший",
    "sim.svgUnavailableMark": "недоступен",
    "sim.shortSnr": "СНР",
    "sim.shortOurNoVat": "ОУР б/НДС",
    "sim.shortOurVat": "ОУР + НДС",
    "table.aria": "Интерактивная таблица операций",
    "table.heading": "Операции выписки и ручная разметка",
    "table.desc": "Измените категорию или режим контрагента в любой строке — дашборд пересчитается мгновенно.",
    "table.searchPlaceholder": "Поиск по контрагенту, БИН/ИИН или назначению…",
    "filter.all": "Все",
    "filter.risk": "Только с рисками",
    "filter.snr": "ст. 286: СНР",
    "filter.unknown": "ст. 286: Неподтв.",
    "filter.p2p": "P2P-переводы",
    "filter.personal": "Личные траты",
    "filter.own": "Свои переводы",
    "filter.manual": "Изменённые вручную",
    "table.clearAlertFilter": "Снять фильтр алерта",
    "table.colDate": "Дата",
    "table.colCounterparty": "Контрагент / БИН",
    "table.colPurpose": "Назначение и причина",
    "table.colAmount": "Сумма",
    "table.colCategory": "Категория операции",
    "table.colRegime": "Режим контрагента",
    "table.colReset": "Сброс",
    "table.visibleSlice": "Показано {from}–{to} из {filtered} (всего {total})",
    "table.visibleAll": "Показано {filtered} из {total}",
    "table.empty": "Нет операций, подходящих под выбранные фильтры.",
    "table.unnamed": "Без наименования",
    "table.resetTxTitle": "Сбросить ручную правку",
    "table.categoryAria": "Категория операции {id}",
    "table.regimeAria": "Режим контрагента {id}",
    "pagination.prev": "Назад",
    "pagination.next": "Вперёд",
    "pagination.allShown": "Показаны все {count} строк",
    "pagination.pageInfo": "Страница {page} из {total}",
    "pagination.perPage": "Постранично (по {size})",
    "pagination.showAll": "Показать все ({count})",
    "printTx.aria": "Печатный реестр рискованных и уточнённых операций",
    "printTx.heading": "Реестр рискованных и уточнённых вручную операций",
    "printTx.colCatRegime": "Категория / Режим",
    "printTx.summaryCount": "В реестре: {count} опер.",
    "printTx.summaryP2p": "P2P-переводы ({count} шт.) сведены помесячно в таблице Приказа № 718",
    "printTx.empty": "Рискованных (ст. 286, личные траты) и изменённых вручную операций не обнаружено.",
    "printTx.manualMark": " · уточнено вручную",
    "cal.aria": "Налоговый календарь РК 2026",
    "cal.heading": "Налоговый календарь РК 2026–2027",
    "cal.subheading": "Ближайшие контрольные сроки с учётом праздников РК",
    "cal.empty": "Событий налогового календаря на ближайший период нет.",
    "cal.overdue": "просрочено на {days} дн.",
    "cal.today": "сегодня",
    "cal.daysLeft": "через {days} дн.",
    "footer.disclaimerHtml":
      "<strong>Правовая оговорка:</strong> «НалогРадар 2026» (SalyqRadar) — инструмент управленческого мониторинга " +
      "и раннего предупреждения рисков по нормам НК РК 2026 и Приказа МФ РК № 718. Сервис не формирует официальную " +
      "налоговую отчётность и не заменяет консультацию сертифицированного бухгалтера.",
    "footer.meta": "Все расчёты выполняются локально в памяти сервера · Лицензия MIT · Tech Orda DevShow 2026",
    categories: {
      business_income: "Выручка / бизнес-поступление",
      mobile_p2p_income: "Мобильный перевод (P2P)",
      refund_income: "Возврат от поставщика",
      own_transfer: "Перевод между своими счетами",
      b2b_expense_our: "B2B-расход (поставщик ОУР)",
      b2b_expense_snr: "B2B-расход (поставщик СНР, ст. 286)",
      b2b_expense_unknown: "B2B-расход (режим не подтверждён)",
      payroll_tax_expense: "Зарплата, налоги и соцплатежи",
      personal_expense: "Личные расходы",
      refund_expense: "Возврат оплаты покупателю",
      bank_fee: "Комиссия банка / РКО",
      other_expense: "Прочие расходы",
    },
    regimes: {
      our: "ОУР (вычет разрешён)",
      snr: "СНР (риск ст. 286)",
      person: "Физлицо",
      self: "Свои счета",
      state: "Бюджет / сотрудники",
      unknown: "Не подтверждён",
    },
    banks: {
      kaspi: "Kaspi Business",
      halyk: "Halyk Onlinebank",
      "1c": "1CClientBankExchange",
      generic: "Банковская выписка",
    },
    entities: { ip: "ИП", too: "ТОО" },
    currentRegimes: {
      snr: "СНР упрощённая декларация",
      our_no_vat: "ОУР без НДС",
      our_vat: "ОУР с НДС 16%",
    },
  },
  kk: {
    pageTitle: "СалықРадар 2026 (SalyqRadar) — ҚР СК 2026 бойынша үзінділерді экспресс-аудиттеу",
    brandMark: "SR",
    "brand.title": "СалықРадар 2026",
    "brand.badge": "ҚР СК 2026 · Жергілікті",
    "brand.subtitle": "Деректерді сыртқы бұлттарға жібермей ЖК мен ЖШС банк үзінділерін экспресс-аудиттеу",
    "lang.switchAria": "Интерфейс тілін таңдау",
    "btn.resetOverrides": "Қолмен түзетулерді қалпына келтіру",
    "btn.printReport": "Есепті жасау (PDF)",
    "intake.aria": "Үзіндіні жүктеу және демо-кейсті таңдау",
    "intake.dropAria": "Үзінді файлын осында тартыңыз немесе таңдау үшін басыңыз",
    "intake.title": "Банк үзіндісін жүктеңіз",
    "intake.dragPrefix": "Файлды осында апарыңыз немесе",
    "intake.pickFile": "дискіден таңдаңыз",
    "intake.formatsHtml": "Пішімдер: <code>.csv</code>, <code>.xlsx</code> (Kaspi / Halyk), <code>.txt</code> (1CClientBankExchange) · 10 МБ дейін",
    "demo.heading": "Дайын демо-үзінділер (1 рет басу)",
    "demo.loading": "Демо-кейстер тізімі жүктелуде…",
    "demo.empty": "Демо-үзінділер табылмады.",
    "server.checking": "Сервер тексерілуде…",
    "server.active": "Сервер белсенді · шегі {mb} МБ",
    "server.offline": "Сервер қолжетімсіз",
    "server.errorPrefix": "Сервер қатесі (код {status}).",
    "loading.demo": "Демо жүктелуде…",
    "loading.upload": "Файл талдануда…",
    "loading.recalc": "Қайта есептелуде…",
    "empty.title": "ҚР Салық кодексі 2026 бойынша үзіндіні тексеруге дайын",
    "empty.desc":
      "Жоғарыдағы үш синтетикалық демо-кейстің бірін таңдаңыз немесе өз үзіндіңізді жүктеңіз: " +
      "қозғалтқыш секундтың үлесінде ҚҚС шегін (43 250 000 ₸), ҚР СК 286-бабы мен № 718 бұйрық тәуекелдерін есептейді, " +
      "АСР мен ЖБР режимдерін салыстырады және операция санаттарын қолмен нақтылауға мүмкіндік береді.",
    "print.headerAria": "Баспа есебінің тақырыбы",
    "print.title": "СалықРадар 2026 (SalyqRadar) — Бухгалтерге арналған басқарушылық есеп",
    "print.subtitle": "ҚР СК 2026 нормалары мен ҚР ҚМ № 718 бұйрығы бойынша банк үзіндісінің экспресс-аудиті",
    "print.generatedLabel": "Жасалған уақыты",
    "print.sourceLabel": "Дереккөз:",
    "print.bankLabel": "Банк / пішім:",
    "print.periodLabel": "Кезең:",
    "print.holderLabel": "Шот иесі:",
    "print.paramsLabel": "Есептеу параметрлері:",
    "print.paramsSummary":
      "{entity} · Ағымдағы режим: {regime} · АСР мөлшерлемесі: {snr} · ҚҚС: {vat} · Расталмаған B2B: {unknown} · Қолмен түзетулер: {overrides}",
    "print.vatIncluded": "ішінде (16/116)",
    "print.vatAdded": "үстінен (+16%)",
    "print.unknownIncluded": "шартты түрде қосылған",
    "print.unknownExcluded": "алынып тасталған (консервативті)",
    "controls.aria": "Салық есебінің параметрлері",
    "controls.heading": "Есептеу параметрлері 2026",
    "controls.entityLabel": "Бизнес нысаны",
    "controls.entityIp": "ЖК (ЖБР-да ЖТС 10% / 15%)",
    "controls.entityToo": "ЖШС (ЖБР-да КТС 20%)",
    "controls.regimeLabel": "Ағымдағы режим",
    "controls.regimeSnr": "Оңайлатылған декларация АСР",
    "controls.regimeOurNoVat": "ҚҚС-сыз ЖБР",
    "controls.regimeOurVat": "16% ҚҚС-пен ЖБР",
    "controls.snrRateLabel": "АСР мөлшерлемесі (мәслихат):",
    "controls.vatModeLabel": "16% ҚҚС моделі",
    "controls.vatIncluded": "ҚҚС есебімен (16/116)",
    "controls.vatAdded": "Үстінен (түсімге +16%)",
    "controls.includeUnknown": "Расталмаған B2B-шығындарды шегерімдерге шартты түрде қосу",
    "kpi.aria": "Ақша ағынының жиынтығы",
    "kpi.netRevenue": "Таза түсім",
    "kpi.grossInflow": "Жалпы кіріс: {amount}",
    "kpi.expenses": "Танылған шығындар",
    "kpi.txCount": "Операция: {total} · түзету: {overrides}",
    "kpi.ownTransfers": "Өз аударымдары алынды",
    "kpi.ownTransfersSub": "Кіріс пен салықта ескерілмейді",
    "kpi.netCashflow": "Таза ақша ағыны",
    "kpi.refunds": "Клиенттерге қайтару: {amount}",
    "warnings.prefix": "Талдау ескертулері:",
    "holder.binPrefix": "БСН/ЖСН",
    "holder.missing": "Тақырыпта шот иесі көрсетілмеген",
    "vat.aria": "ҚҚС шегі радары",
    "vat.heading": "ҚҚС шегі радары (10 000 АЕК)",
    "vat.statusOk": "Қауіпсіз аймақ",
    "vat.statusWarning": "Назар аймағы (>=70%)",
    "vat.statusCritical": "Сыни жақындау",
    "vat.statusExceeded": "Шек асылды!",
    "vat.accumulatedLabel": "Жинақталған айналым",
    "vat.remainingLabel": "Шекке дейінгі қалдық",
    "vat.exceededLabel": "Шектен асу сомасы",
    "vat.thresholdLabel": "ҚҚС шегі 2026",
    "vat.progressAria": "ҚҚС шегіне ілгерілеу",
    "vat.mark70Title": "Назар аймағы 70%",
    "vat.mark90Title": "Сыни аймақ 90%",
    "vat.progressPct": "10 000 АЕК лимитінің {pct}%",
    "vat.forecastExceeded": "Асу күні: {date} · өтінішті {deadline} дейін беру (5 жұм. күні)",
    "vat.forecastTentative": " (шамамен, < 7 күн)",
    "vat.forecastPace": "Қарқыны {daily}/күн · шек болжамы: {date} ({days} күннен кейін){tentative}",
    "vat.forecastNone": "Ағымдағы қарқынмен шекке жақын арада жетпейді",
    "vat.chartTitle": "Айлар бойынша өспелі айналым vs 43 250 000 ₸ шегі",
    "vat.chartEmpty": "График құру үшін түсім деректері жеткіліксіз.",
    "vat.chartAria": "ҚҚС шегіне қатысты айлар бойынша өспелі айналым графигі",
    "vat.chartThreshold": "ҚҚС шегі 43,25 млн ₸",
    "vat.chartTooltip": "{month}: ай ішінде {monthly}, өспелі қорытынды {cumulative}",
    "risks.aria": "Салық тәуекелдерінің детекторы",
    "risks.heading": "Тәуекел-радар: ҚР СК 286-бабы және № 718 бұйрық",
    "risks.noneTitle": "Сыни салық тәуекелдері анықталған жоқ",
    "risks.noneDesc": "Тексерілген барлық операциялар ҚР СК 286-бабы мен № 718 бұйрық шектерін бұзбайды.",
    "risks.showBtn": "Көрсету ({count})",
    "risks.art286Title": "ҚР СК 286-бабы бойынша B2B шегерімдері",
    "risks.snrAmount": "АСР-дан сатып алу:",
    "risks.snrLoss": "Тікелей салық шығыны:",
    "risks.unkAmount": "Расталмаған B2B:",
    "risks.potentialLoss": "Ықтимал тәуекел:",
    "risks.mixedTitle": "Жеке және бизнес-операциялардың араласуы",
    "risks.mixedPersonal": "Шоттан жеке шығындар:",
    "risks.mixedP2p": "Тән емес P2P (ЖШС үшін):",
    "risks.mixedLevel": "Тәуекел деңгейі:",
    "risks.levelOk": "Бұзушылық жоқ",
    "risks.levelWarning": "Назар аударуды қажет етеді",
    "risks.levelCritical": "Жоғары тәуекел",
    "risks.mobileTitle": "Жеке тұлғалардан мобильді аударымдар (ҚР ҚМ № 718 бұйрығы)",
    "risks.mobileTriggered": "3 айлық өлшемшарт асылды",
    "risks.mobileEarly": "Ерте ескерту (>=70%)",
    "risks.mobileOk": "Қалыпты шекте",
    "risks.mobileEmpty": "Жеке тұлғалардан кіріс P2P-аударымдар табылмады.",
    "risks.mobileColMonth": "Ай",
    "risks.mobileColSenders": "Бірегей жіб. / 100",
    "risks.mobileColCount": "Аударым саны",
    "risks.mobileColAmount": "Сомасы",
    "risks.mobileColAnon": "Иесіз",
    "sim.aria": "2026 салық режимдерінің симуляторы",
    "sim.heading": "Режимдер симуляторы 2026: АСР vs ҚҚС-сыз ЖБР vs 16% ҚҚС-пен ЖБР",
    "sim.subheading": "Үзіндінің нақты операциялары бойынша салыстыру",
    "sim.chartTitle": "Қорытынды салық жүктемесін салыстыру (₸)",
    "sim.legendAria": "Диаграмманың шартты белгілері",
    "sim.legendIncome": "КТС / ЖТС / АСР",
    "sim.legendVat": "Төленетін ҚҚС 16%",
    "sim.legendBest": "Оңтайлы режим",
    "sim.badgeOptimal": "Оңтайлы",
    "sim.badgeUnavailable": "Қолжетімсіз",
    "sim.badgeCurrent": "Ағымдағы",
    "sim.ipRefLabel": "ЖК өзі үшін жарналар (анықт.):",
    "sim.effectiveRate": "Тиімді мөлшерлеме:",
    "sim.incomeTaxLabel": "КТС / ЖТС / АСР:",
    "sim.vatPayableLabel": "Төленетін ҚҚС:",
    "sim.nonDeductibleLabel": "286-баппен алынғаны:",
    "sim.svgAria": "Режимдердің салық жүктемесін салыстыру бағаналы диаграммасы",
    "sim.svgTooltip": "{name}: табыс салығы {income}, ҚҚС {vat}, барлығы {total}",
    "sim.svgBestMark": "★ үздік",
    "sim.svgUnavailableMark": "қолжетімсіз",
    "sim.shortSnr": "АСР",
    "sim.shortOurNoVat": "ЖБР ҚҚС-сыз",
    "sim.shortOurVat": "ЖБР + ҚҚС",
    "table.aria": "Операциялардың интерактивті кестесі",
    "table.heading": "Үзінді операциялары және қолмен белгілеу",
    "table.desc": "Кез келген жолда санатты немесе контрагент режимін өзгертіңіз — есеп лезде қайта есептеледі.",
    "table.searchPlaceholder": "Контрагент, БСН/ЖСН немесе мақсаты бойынша іздеу…",
    "filter.all": "Барлығы",
    "filter.risk": "Тек тәуекелді",
    "filter.snr": "286-б.: АСР",
    "filter.unknown": "286-б.: Расталм.",
    "filter.p2p": "P2P-аударымдар",
    "filter.personal": "Жеке шығындар",
    "filter.own": "Өз аударымдары",
    "filter.manual": "Қолмен өзгертілген",
    "table.clearAlertFilter": "Ескерту сүзгісін өшіру",
    "table.colDate": "Күні",
    "table.colCounterparty": "Контрагент / БСН",
    "table.colPurpose": "Төлем мақсаты және себебі",
    "table.colAmount": "Сомасы",
    "table.colCategory": "Операция санаты",
    "table.colRegime": "Контрагент режимі",
    "table.colReset": "Қалпына",
    "table.visibleSlice": "Көрсетілді {from}–{to} / {filtered} (барлығы {total})",
    "table.visibleAll": "Көрсетілді {filtered} / {total}",
    "table.empty": "Таңдалған сүзгілерге сәйкес операциялар жоқ.",
    "table.unnamed": "Атауы жоқ",
    "table.resetTxTitle": "Қолмен түзетуді болдырмау",
    "table.categoryAria": "{id} операциясының санаты",
    "table.regimeAria": "{id} контрагентінің режимі",
    "pagination.prev": "Артқа",
    "pagination.next": "Алға",
    "pagination.allShown": "Барлық {count} жол көрсетілді",
    "pagination.pageInfo": "{page}-бет / {total}",
    "pagination.perPage": "Беттеп ({size} жолдан)",
    "pagination.showAll": "Барлығын көрсету ({count})",
    "printTx.aria": "Тәуекелді және қолмен нақтыланған операциялар тізілімі",
    "printTx.heading": "Тәуекелді және қолмен нақтыланған операциялар тізілімі",
    "printTx.colCatRegime": "Санат / Режим",
    "printTx.summaryCount": "Тізілімде: {count} опер.",
    "printTx.summaryP2p": "P2P-аударымдар ({count} дана) № 718 бұйрық кестесінде айлар бойынша жинақталды",
    "printTx.empty": "Тәуекелді (286-бап, жеке шығындар) және қолмен өзгертілген операциялар табылмады.",
    "printTx.manualMark": " · қолмен нақтыланды",
    "cal.aria": "ҚР салық күнтізбесі 2026",
    "cal.heading": "ҚР салық күнтізбесі 2026–2027",
    "cal.subheading": "ҚР мерекелерін ескере отырып жақын бақылау мерзімдері",
    "cal.empty": "Жақын кезеңге арналған салық күнтізбесі оқиғалары жоқ.",
    "cal.overdue": "мерзімі {days} күнге өтті",
    "cal.today": "бүгін",
    "cal.daysLeft": "{days} күннен кейін",
    "footer.disclaimerHtml":
      "<strong>Құқықтық ескертпе:</strong> «СалықРадар 2026» (SalyqRadar) — ҚР СК 2026 нормалары мен ҚР ҚМ № 718 " +
      "бұйрығы бойынша басқарушылық мониторинг және тәуекелдерді ерте ескерту құралы. Сервис ресми салық " +
      "есептілігін қалыптастырмайды және сертификатталған бухгалтер кеңесін алмастырмайды.",
    "footer.meta": "Барлық есептеулер сервер жадында жергілікті орындалады · MIT лицензиясы · Tech Orda DevShow 2026",
    categories: {
      business_income: "Түсім / бизнес-кіріс",
      mobile_p2p_income: "Мобильді аударым (P2P)",
      refund_income: "Жеткізушіден қайтару",
      own_transfer: "Өз шоттары арасындағы аударым",
      b2b_expense_our: "B2B-шығын (ЖБР жеткізушісі)",
      b2b_expense_snr: "B2B-шығын (АСР жеткізушісі, 286-б.)",
      b2b_expense_unknown: "B2B-шығын (режим расталмаған)",
      payroll_tax_expense: "Жалақы, салық және әлеуметтік төлемдер",
      personal_expense: "Жеке шығындар",
      refund_expense: "Сатып алушыға төлемді қайтару",
      bank_fee: "Банк комиссиясы / ЕКҚ",
      other_expense: "Өзге шығындар",
    },
    regimes: {
      our: "ЖБР (шегерім рұқсат етілген)",
      snr: "АСР (286-бап тәуекелі)",
      person: "Жеке тұлға",
      self: "Өз шоттары",
      state: "Бюджет / қызметкерлер",
      unknown: "Расталмаған",
    },
    banks: {
      kaspi: "Kaspi Business",
      halyk: "Halyk Onlinebank",
      "1c": "1CClientBankExchange",
      generic: "Банк үзіндісі",
    },
    entities: { ip: "ЖК", too: "ЖШС" },
    currentRegimes: {
      snr: "Оңайлатылған декларация АСР",
      our_no_vat: "ҚҚС-сыз ЖБР",
      our_vat: "16% ҚҚС-пен ЖБР",
    },
  },
};

const FORMAT_LABELS = {
  xlsx: "XLSX",
  csv: "CSV",
  "1c_txt": "1С (.txt)",
};

const CATEGORY_ORDER = [
  "business_income",
  "mobile_p2p_income",
  "refund_income",
  "own_transfer",
  "b2b_expense_our",
  "b2b_expense_snr",
  "b2b_expense_unknown",
  "payroll_tax_expense",
  "personal_expense",
  "refund_expense",
  "bank_fee",
  "other_expense",
];

const REGIME_ORDER = ["our", "snr", "person", "self", "state", "unknown"];

const PAGE_SIZE = 50;
let snrRateDebounceTimer = null;

function readSavedLang() {
  try {
    const saved = window.localStorage.getItem(LANG_STORAGE_KEY);
    return saved === "kk" ? "kk" : "ru";
  } catch {
    return "ru";
  }
}

const state = {
  lang: readSavedLang(),
  serverOnline: null,
  maxUploadBytes: 10 * 1024 * 1024,
  demos: [],
  sessionId: null,
  sourceName: "",
  demoId: null,
  report: null,
  tagOverrides: {},
  regimeOverrides: {},
  filter: "all",
  search: "",
  alertFilterIds: null,
  page: 1,
  showAllRows: false,
  isBusy: false,
};

const el = {};

function t(key, vars = null) {
  const dict = I18N[state.lang] || I18N.ru;
  let text = dict[key] ?? I18N.ru[key] ?? key;
  if (vars) {
    for (const [k, v] of Object.entries(vars)) {
      text = text.replaceAll(`{${k}}`, String(v ?? ""));
    }
  }
  return text;
}

function getCategoryLabel(code) {
  const dict = I18N[state.lang] || I18N.ru;
  return dict.categories?.[code] || I18N.ru.categories?.[code] || code;
}

function getRegimeLabel(code) {
  const dict = I18N[state.lang] || I18N.ru;
  return dict.regimes?.[code] || I18N.ru.regimes?.[code] || code;
}

function getBankLabel(code) {
  const dict = I18N[state.lang] || I18N.ru;
  return dict.banks?.[code] || I18N.ru.banks?.[code] || code;
}

function getEntityLabel(code) {
  const dict = I18N[state.lang] || I18N.ru;
  return dict.entities?.[code] || I18N.ru.entities?.[code] || code;
}

function getCurrentRegimeLabel(code) {
  const dict = I18N[state.lang] || I18N.ru;
  return dict.currentRegimes?.[code] || I18N.ru.currentRegimes?.[code] || code;
}

function cacheElements() {
  const ids = [
    "brand-mark", "lang-switch",
    "session-meta", "meta-source", "meta-bank", "meta-period", "meta-holder",
    "btn-reset-overrides", "overrides-count-badge", "btn-print-report",
    "drop-zone", "file-input", "btn-pick-file", "demo-buttons",
    "intake-loading-indicator", "server-status-pill",
    "error-banner", "warnings-banner", "empty-state", "dashboard", "recalc-indicator",
    "print-generated-at", "print-meta-source", "print-meta-bank",
    "print-meta-period", "print-meta-holder", "print-meta-params",
    "print-tx-summary", "print-tx-body",
    "param-entity-type", "param-current-regime", "param-snr-rate", "param-snr-rate-label",
    "param-vat-mode", "param-include-unknown",
    "kpi-net-revenue", "kpi-gross-inflow", "kpi-expenses", "kpi-tx-count",
    "kpi-own-transfers", "kpi-net-cashflow", "kpi-refunds",
    "vat-status-badge", "vat-accumulated", "vat-remaining-label", "vat-remaining",
    "vat-threshold", "vat-progress-fill", "vat-progress-percent", "vat-forecast-text",
    "vat-note", "vat-svg-container",
    "risks-count-badge", "risk-alerts-list", "risk-286-snr-amount", "risk-286-snr-loss",
    "risk-286-unk-amount", "risk-286-potential-loss", "risk-mixed-personal",
    "risk-mixed-p2p", "risk-mixed-level", "mobile-summary-badge", "mobile-stats-body",
    "regime-cards", "regime-svg-container",
    "tx-visible-count", "tx-search", "tx-filter-pills", "btn-clear-alert-filter",
    "tx-tbody", "tx-pagination", "tx-page-info", "btn-prev-page", "btn-next-page", "btn-toggle-all",
    "calendar-list",
  ];
  for (const id of ids) {
    el[id] = document.getElementById(id);
  }
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

const kztFmt = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 });
const kztPreciseFmt = new Intl.NumberFormat("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function formatKzt(value, precise = false) {
  const num = Number(value || 0);
  const formatted = precise ? kztPreciseFmt.format(num) : kztFmt.format(Math.round(num));
  return `${formatted}\u00A0₸`;
}

function formatShortKzt(value) {
  const num = Number(value || 0);
  if (Math.abs(num) >= 1_000_000) {
    return `${(num / 1_000_000).toFixed(2).replace(/\.?0+$/, "")}M`;
  }
  if (Math.abs(num) >= 1_000) {
    return `${Math.round(num / 1_000)}k`;
  }
  return `${Math.round(num)}`;
}

function formatTxReason(reason) {
  const text = String(reason || "");
  if (/:/.test(text)) {
    const withRegime = text.replace(/:\s*(our|snr|person|self|state|unknown)\s*$/i, (_, code) => {
      return `: ${getRegimeLabel(code.toLowerCase())}`;
    });
    if (withRegime !== text) return withRegime;

    const withCat = text.replace(
      /:\s*(business_income|mobile_p2p_income|refund_income|own_transfer|b2b_expense_our|b2b_expense_snr|b2b_expense_unknown|payroll_tax_expense|personal_expense|refund_expense|bank_fee|other_expense)\s*$/i,
      (_, code) => `: ${getCategoryLabel(code.toLowerCase())}`
    );
    return withCat;
  }
  return text;
}

function formatSignalsBadge(count) {
  if (state.lang === "kk") {
    return `${count} белгі`;
  }
  const word = count === 1 ? "сигнал" : count >= 2 && count <= 4 ? "сигнала" : "сигналов";
  return `${count} ${word}`;
}

function setLoadingState(text) {
  const msg = text || "";
  el["recalc-indicator"].textContent = msg;
  el["intake-loading-indicator"].textContent = msg;
  state.isBusy = Boolean(msg);
  el["demo-buttons"].querySelectorAll(".demo-btn").forEach((btn) => {
    btn.disabled = state.isBusy;
  });
}

function formatDateRu(isoDate) {
  if (!isoDate) return "—";
  const parts = String(isoDate).split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}.${parts[1]}.${parts[0]}`;
}

function updateServerStatusPill() {
  if (state.serverOnline === true) {
    el["server-status-pill"].textContent = t("server.active", {
      mb: Math.round(state.maxUploadBytes / (1024 * 1024)),
    });
  } else if (state.serverOnline === false) {
    el["server-status-pill"].textContent = t("server.offline");
  } else {
    el["server-status-pill"].textContent = t("server.checking");
  }
}

function applyStaticTranslations() {
  document.documentElement.lang = state.lang;
  document.title = t("pageTitle");
  if (el["brand-mark"]) el["brand-mark"].textContent = t("brandMark");

  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-html]").forEach((node) => {
    node.innerHTML = t(node.dataset.i18nHtml);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.setAttribute("placeholder", t(node.dataset.i18nPlaceholder));
  });
  document.querySelectorAll("[data-i18n-title]").forEach((node) => {
    node.setAttribute("title", t(node.dataset.i18nTitle));
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((node) => {
    node.setAttribute("aria-label", t(node.dataset.i18nAria));
  });

  if (el["lang-switch"]) {
    el["lang-switch"].querySelectorAll(".lang-btn").forEach((btn) => {
      const active = btn.dataset.lang === state.lang;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  updateServerStatusPill();
}

function showError(message) {
  if (!message) {
    el["error-banner"].classList.add("hidden");
    el["error-banner"].textContent = "";
    return;
  }
  el["error-banner"].textContent = message;
  el["error-banner"].classList.remove("hidden");
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const errMsg = data?.error?.message || t("server.errorPrefix", { status: response.status });
    throw new Error(errMsg);
  }
  return data;
}

async function refreshDemosList() {
  const demosData = await apiRequest(`/api/demos?lang=${encodeURIComponent(state.lang)}`);
  state.demos = demosData.demos || [];
  renderDemoButtons();
}

async function loadServerAndDemos() {
  try {
    const [health, demosData] = await Promise.all([
      apiRequest(`/api/health?lang=${encodeURIComponent(state.lang)}`),
      apiRequest(`/api/demos?lang=${encodeURIComponent(state.lang)}`),
    ]);
    state.serverOnline = true;
    state.maxUploadBytes = Number(health.max_upload_bytes || 10 * 1024 * 1024);
    updateServerStatusPill();
    state.demos = demosData.demos || [];
    renderDemoButtons();
  } catch (err) {
    state.serverOnline = false;
    updateServerStatusPill();
    showError(err.message);
  }
}

function renderDemoButtons() {
  if (!state.demos.length) {
    el["demo-buttons"].innerHTML = `<div class="demo-loading">${escapeHtml(t("demo.empty"))}</div>`;
    return;
  }
  el["demo-buttons"].innerHTML = state.demos
    .map((demo) => {
      const isActive = state.demoId === demo.id;
      const fmtLabel = FORMAT_LABELS[demo.format] || demo.format;
      return `
        <button type="button" class="demo-btn ${isActive ? "active" : ""}" data-demo-id="${escapeHtml(demo.id)}">
          <span class="demo-btn-fmt">${escapeHtml(fmtLabel)}</span>
          <span class="demo-btn-title">${escapeHtml(demo.title)}</span>
          <span class="demo-btn-desc">${escapeHtml(demo.description)}</span>
        </button>
      `;
    })
    .join("");
}

function applySessionPayload(payload) {
  showError("");
  state.sessionId = payload.session_id;
  state.sourceName = payload.source_name;
  state.demoId = payload.demo_id || null;
  state.report = payload.report;
  state.tagOverrides = { ...(payload.report?.params?.tag_overrides || {}) };
  state.regimeOverrides = { ...(payload.report?.params?.regime_overrides || {}) };
  state.filter = "all";
  state.search = "";
  state.alertFilterIds = null;
  state.page = 1;
  state.showAllRows = false;

  el["tx-search"].value = "";
  el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.filter === "all");
  });

  renderDemoButtons();
  renderAll();
}

async function runDemo(demoId) {
  showError("");
  setLoadingState(t("loading.demo"));
  try {
    const data = await apiRequest(`/api/analyze/demo?lang=${encodeURIComponent(state.lang)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ demo_id: demoId, lang: state.lang }),
    });
    applySessionPayload(data);
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
  }
}

async function uploadStatementFile(file) {
  if (!file) return;
  showError("");
  setLoadingState(t("loading.upload"));

  const params = state.report
    ? collectControlParams()
    : {
        entity_type: el["param-entity-type"].value,
        current_regime: el["param-current-regime"].value,
        snr_rate: Number(el["param-snr-rate"].value),
        vat_mode: el["param-vat-mode"].value,
        include_unknown_b2b_in_deductions: el["param-include-unknown"].checked,
        lang: state.lang,
      };

  const formData = new FormData();
  formData.append("file", file, file.name);
  formData.append("params", JSON.stringify(params));

  try {
    const data = await apiRequest(`/api/analyze/upload?lang=${encodeURIComponent(state.lang)}`, {
      method: "POST",
      body: formData,
    });
    applySessionPayload(data);
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
    el["file-input"].value = "";
  }
}

function collectControlParams() {
  return {
    entity_type: el["param-entity-type"].value,
    current_regime: el["param-current-regime"].value,
    snr_rate: Number(el["param-snr-rate"].value),
    vat_mode: el["param-vat-mode"].value,
    include_unknown_b2b_in_deductions: el["param-include-unknown"].checked,
    tag_overrides: state.tagOverrides,
    regime_overrides: state.regimeOverrides,
    lang: state.lang,
  };
}

async function recalculateSession(overrideUpdates = null) {
  if (!state.sessionId) return;
  showError("");
  setLoadingState(t("loading.recalc"));

  const bodyPayload = {
    ...collectControlParams(),
    ...(overrideUpdates || {}),
  };

  try {
    const data = await apiRequest(
      `/api/sessions/${encodeURIComponent(state.sessionId)}/recalculate?lang=${encodeURIComponent(state.lang)}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload),
      }
    );
    state.report = data.report;
    state.tagOverrides = { ...(data.report?.params?.tag_overrides || {}) };
    state.regimeOverrides = { ...(data.report?.params?.regime_overrides || {}) };
    renderAll();
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
  }
}

async function setLanguage(nextLang) {
  const normalized = nextLang === "kk" ? "kk" : "ru";
  if (normalized === state.lang) return;
  state.lang = normalized;
  try {
    window.localStorage.setItem(LANG_STORAGE_KEY, normalized);
  } catch {
    // Игнорируем ограничения localStorage в приватном режиме
  }
  applyStaticTranslations();

  try {
    await refreshDemosList();
  } catch (err) {
    showError(err.message);
  }

  if (state.sessionId) {
    await recalculateSession();
  }
}

function renderAll() {
  const report = state.report;
  if (!report) return;

  el["empty-state"].classList.add("hidden");
  el["dashboard"].classList.remove("hidden");
  el["session-meta"].classList.remove("hidden");

  renderHeaderMeta(report);
  renderPrintHeader(report);
  renderWarnings(report);
  syncControlInputs(report.params);
  renderKpis(report.summary);
  renderVatTracker(report.vat_tracker);
  renderRisks(report.risks);
  renderSimulator(report.regime_comparison);
  renderTransactionsTable(report.transactions);
  renderPrintTransactions(report.transactions);
  renderCalendar(report.calendar);
}

function buildHolderLabel(report) {
  const holder = String(report.account_holder || "").trim();
  const bin = String(report.account_holder_bin || "").trim();
  const binLabel = t("holder.binPrefix");
  if (holder && bin) {
    return holder.includes(bin) ? holder : `${holder} · ${binLabel} ${bin}`;
  }
  return holder || (bin ? `${binLabel} ${bin}` : t("holder.missing"));
}

function renderHeaderMeta(report) {
  el["meta-source"].textContent = state.sourceName;
  el["meta-bank"].textContent = getBankLabel(report.detected_bank);
  const start = formatDateRu(report.summary.period_start);
  const end = formatDateRu(report.summary.period_end);
  el["meta-period"].textContent = `${start} — ${end}`;
  el["meta-holder"].textContent = buildHolderLabel(report);

  const overridesCount = report.summary.manual_overrides_count || 0;
  el["overrides-count-badge"].textContent = String(overridesCount);
  el["btn-reset-overrides"].classList.toggle("hidden", overridesCount === 0);
}

function renderPrintHeader(report) {
  const params = report.params || {};
  const start = formatDateRu(report.summary.period_start);
  const end = formatDateRu(report.summary.period_end);
  const entityLabel = getEntityLabel(params.entity_type);
  const regimeLabel = getCurrentRegimeLabel(params.current_regime);
  const snrPct = `${(Number(params.snr_rate || 0.04) * 100).toFixed(1)}%`;
  const vatLabel = params.vat_mode === "added" ? t("print.vatAdded") : t("print.vatIncluded");
  const unknownLabel = params.include_unknown_b2b_in_deductions ? t("print.unknownIncluded") : t("print.unknownExcluded");
  const overridesCount = report.summary.manual_overrides_count || 0;

  el["print-generated-at"].textContent = new Date().toLocaleString(state.lang === "kk" ? "kk-KZ" : "ru-RU");
  el["print-meta-source"].textContent = state.sourceName || "—";
  el["print-meta-bank"].textContent = getBankLabel(report.detected_bank) || "—";
  el["print-meta-period"].textContent = `${start} — ${end}`;
  el["print-meta-holder"].textContent = buildHolderLabel(report);
  el["print-meta-params"].textContent = t("print.paramsSummary", {
    entity: entityLabel,
    regime: regimeLabel,
    snr: snrPct,
    vat: vatLabel,
    unknown: unknownLabel,
    overrides: overridesCount,
  });
}

function renderWarnings(report) {
  const warnings = report.warnings || [];
  if (!warnings.length) {
    el["warnings-banner"].classList.add("hidden");
    el["warnings-banner"].innerHTML = "";
    return;
  }
  el["warnings-banner"].innerHTML = `<strong>${escapeHtml(t("warnings.prefix"))}</strong> ${warnings.map(escapeHtml).join(" · ")}`;
  el["warnings-banner"].classList.remove("hidden");
}

function syncControlInputs(params) {
  if (!params) return;
  el["param-entity-type"].value = params.entity_type;
  el["param-current-regime"].value = params.current_regime;
  el["param-snr-rate"].value = String(params.snr_rate);
  el["param-snr-rate-label"].textContent = `${(Number(params.snr_rate) * 100).toFixed(1)}%`;
  el["param-vat-mode"].value = params.vat_mode;
  el["param-include-unknown"].checked = Boolean(params.include_unknown_b2b_in_deductions);
}

function renderKpis(summary) {
  el["kpi-net-revenue"].textContent = formatKzt(summary.net_revenue_kzt);
  el["kpi-gross-inflow"].textContent = t("kpi.grossInflow", { amount: formatKzt(summary.gross_inflow_kzt) });
  el["kpi-expenses"].textContent = formatKzt(summary.recognized_expenses_kzt);
  el["kpi-tx-count"].textContent = t("kpi.txCount", {
    total: summary.total_transactions,
    overrides: summary.manual_overrides_count,
  });
  el["kpi-own-transfers"].textContent = formatKzt(summary.excluded_own_transfers_kzt);
  el["kpi-net-cashflow"].textContent = formatKzt(summary.net_cashflow_kzt);
  el["kpi-net-cashflow"].className = `kpi-value tabular-nums ${summary.net_cashflow_kzt < 0 ? "text-danger" : "text-ok"}`;
  el["kpi-refunds"].textContent = t("kpi.refunds", { amount: formatKzt(summary.refunds_to_customers_kzt) });
}

function renderVatTracker(vat) {
  const statusMap = {
    ok: { text: t("vat.statusOk"), cls: "badge-ok" },
    warning: { text: t("vat.statusWarning"), cls: "badge-warning" },
    critical: { text: t("vat.statusCritical"), cls: "badge-critical" },
    exceeded: { text: t("vat.statusExceeded"), cls: "badge-critical" },
  };
  const st = statusMap[vat.status_level] || statusMap.ok;
  el["vat-status-badge"].textContent = st.text;
  el["vat-status-badge"].className = `badge ${st.cls}`;

  el["vat-accumulated"].textContent = formatKzt(vat.accumulated_turnover_kzt);
  el["vat-threshold"].textContent = formatKzt(vat.threshold_kzt);

  if (vat.is_exceeded) {
    el["vat-remaining-label"].textContent = t("vat.exceededLabel");
    el["vat-remaining"].textContent = `+${formatKzt(vat.exceeded_by_kzt)}`;
    el["vat-remaining"].className = "metric-big tabular-nums text-danger";
  } else {
    el["vat-remaining-label"].textContent = t("vat.remainingLabel");
    el["vat-remaining"].textContent = formatKzt(vat.remaining_kzt);
    el["vat-remaining"].className = "metric-big tabular-nums";
  }

  const pct = Math.max(0, Number(vat.progress_percent || 0));
  el["vat-progress-fill"].style.width = `${Math.min(100, pct).toFixed(1)}%`;
  el["vat-progress-fill"].className = `progress-fill ${vat.status_level}`;
  el["vat-progress-percent"].textContent = t("vat.progressPct", { pct: pct.toFixed(1) });

  if (vat.is_exceeded) {
    el["vat-forecast-text"].textContent = t("vat.forecastExceeded", {
      date: formatDateRu(vat.exceeded_date),
      deadline: formatDateRu(vat.filing_deadline),
    });
  } else if (vat.projected_exceed_date) {
    const tentative = vat.is_projection_tentative ? t("vat.forecastTentative") : "";
    el["vat-forecast-text"].textContent = t("vat.forecastPace", {
      daily: formatKzt(vat.daily_avg_turnover_kzt),
      date: formatDateRu(vat.projected_exceed_date),
      days: vat.days_to_threshold,
      tentative,
    });
  } else {
    el["vat-forecast-text"].textContent = t("vat.forecastNone");
  }

  el["vat-note"].textContent = vat.note || "";
  renderVatSvgChart(vat);
}

function renderVatSvgChart(vat) {
  const points = vat.monthly_cumulative || [];
  if (!points.length) {
    el["vat-svg-container"].innerHTML = `<div class="muted-label">${escapeHtml(t("vat.chartEmpty"))}</div>`;
    return;
  }

  const width = 580;
  const height = 220;
  const pad = { top: 22, right: 20, bottom: 34, left: 58 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const threshold = Number(vat.threshold_kzt || 43250000);
  const maxCum = Math.max(...points.map((p) => Number(p.cumulative_turnover_kzt || 0)), threshold);
  const yMax = (maxCum > 0 ? maxCum : threshold) * 1.15;

  const xFor = (idx) => {
    if (points.length === 1) return pad.left + innerW / 2;
    return pad.left + (idx / (points.length - 1)) * innerW;
  };
  const yFor = (val) => pad.top + innerH - (val / yMax) * innerH;

  const thresholdY = yFor(threshold);
  const lineCoords = points.map((p, i) => [xFor(i), yFor(Number(p.cumulative_turnover_kzt || 0))]);
  const linePath = lineCoords.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${lineCoords[lineCoords.length - 1][0].toFixed(1)},${(pad.top + innerH).toFixed(1)} L${lineCoords[0][0].toFixed(1)},${(pad.top + innerH).toFixed(1)} Z`;

  const gridLines = [0, 0.5, 1].map((ratio) => {
    const val = yMax * ratio;
    const y = yFor(val);
    return `
      <line x1="${pad.left}" y1="${y.toFixed(1)}" x2="${width - pad.right}" y2="${y.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/>
      <text x="${pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" fill="#64748b">${(val / 1_000_000).toFixed(1)}M</text>
    `;
  }).join("");

  const dotsAndLabels = points.map((p, i) => {
    const [x, y] = lineCoords[i];
    const cumVal = Number(p.cumulative_turnover_kzt || 0);
    const monLabel = p.month.slice(5) + "." + p.month.slice(2, 4);
    const over = cumVal > threshold;
    const tip = t("vat.chartTooltip", {
      month: p.month,
      monthly: formatKzt(p.monthly_turnover_kzt),
      cumulative: formatKzt(cumVal),
    });
    return `
      <g>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="${over ? "#dc2626" : "#0f4c81"}" stroke="#ffffff" stroke-width="1.5">
          <title>${escapeHtml(tip)}</title>
        </circle>
        <text x="${x.toFixed(1)}" y="${height - 10}" text-anchor="middle" font-size="10.5" fill="#475569">${escapeHtml(monLabel)}</text>
      </g>
    `;
  }).join("");

  el["vat-svg-container"].innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(t("vat.chartAria"))}">
      ${gridLines}
      <path d="${areaPath}" fill="rgba(15, 76, 129, 0.12)"></path>
      <path d="${linePath}" fill="none" stroke="#0f4c81" stroke-width="2.5"></path>
      <line x1="${pad.left}" y1="${thresholdY.toFixed(1)}" x2="${width - pad.right}" y2="${thresholdY.toFixed(1)}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>
      <text x="${pad.left + 6}" y="${Math.max(12, thresholdY - 6).toFixed(1)}" text-anchor="start" font-size="10.5" font-weight="700" fill="#dc2626">${escapeHtml(t("vat.chartThreshold"))}</text>
      ${dotsAndLabels}
    </svg>
  `;
}

function renderRisks(risks) {
  const alerts = risks.alerts || [];
  el["risks-count-badge"].textContent = formatSignalsBadge(alerts.length);
  el["risks-count-badge"].className = `badge ${
    alerts.some((a) => a.severity === "critical") ? "badge-critical" : alerts.length ? "badge-warning" : "badge-ok"
  }`;

  if (!alerts.length) {
    el["risk-alerts-list"].innerHTML = `<div class="alert-item"><div><div class="alert-item-title">${escapeHtml(t("risks.noneTitle"))}</div><p class="alert-item-desc">${escapeHtml(t("risks.noneDesc"))}</p></div></div>`;
  } else {
    el["risk-alerts-list"].innerHTML = alerts
      .map((alert) => {
        const hasIds = (alert.transaction_ids || []).length > 0;
        const showLabel = t("risks.showBtn", { count: (alert.transaction_ids || []).length });
        return `
          <div class="alert-item ${escapeHtml(alert.severity)}">
            <div>
              <div class="alert-item-title">${escapeHtml(alert.title)}</div>
              <p class="alert-item-desc">${escapeHtml(alert.description)}</p>
            </div>
            <div class="alert-item-side">
              <strong class="tabular-nums">${formatKzt(alert.amount_kzt)}</strong>
              ${hasIds ? `<button type="button" class="btn btn-sm btn-ghost js-filter-alert" data-alert-code="${escapeHtml(alert.code)}">${escapeHtml(showLabel)}</button>` : ""}
            </div>
          </div>
        `;
      })
      .join("");
  }

  const art286 = risks.art_286;
  el["risk-286-snr-amount"].textContent = formatKzt(art286.confirmed_snr_amount_kzt);
  el["risk-286-snr-loss"].textContent = `${formatKzt(art286.confirmed_tax_loss_kzt)} (${art286.applied_tax_rate_percent}%)`;
  el["risk-286-unk-amount"].textContent = formatKzt(art286.unknown_regime_amount_kzt);
  el["risk-286-potential-loss"].textContent = formatKzt(art286.potential_tax_loss_kzt);

  const mixed = risks.mixed_personal;
  const mixedLevelNames = {
    ok: t("risks.levelOk"),
    warning: t("risks.levelWarning"),
    critical: t("risks.levelCritical"),
  };
  el["risk-mixed-personal"].textContent = formatKzt(mixed.personal_expenses_kzt);
  el["risk-mixed-p2p"].textContent = formatKzt(mixed.p2p_on_business_account_kzt);
  el["risk-mixed-level"].textContent = mixedLevelNames[mixed.risk_level] || mixed.risk_level;

  const mobile = risks.mobile_transfers;
  if (mobile.is_triggered) {
    el["mobile-summary-badge"].textContent = t("risks.mobileTriggered");
    el["mobile-summary-badge"].className = "badge badge-critical";
  } else if (mobile.is_early_warning) {
    el["mobile-summary-badge"].textContent = t("risks.mobileEarly");
    el["mobile-summary-badge"].className = "badge badge-warning";
  } else {
    el["mobile-summary-badge"].textContent = t("risks.mobileOk");
    el["mobile-summary-badge"].className = "badge badge-ok";
  }

  const mStats = mobile.monthly_stats || [];
  if (!mStats.length) {
    el["mobile-stats-body"].innerHTML = `<div class="muted-label">${escapeHtml(t("risks.mobileEmpty"))}</div>`;
  } else {
    el["mobile-stats-body"].innerHTML = `
      <table class="mini-table tabular-nums">
        <thead>
          <tr>
            <th>${escapeHtml(t("risks.mobileColMonth"))}</th>
            <th>${escapeHtml(t("risks.mobileColSenders"))}</th>
            <th>${escapeHtml(t("risks.mobileColCount"))}</th>
            <th>${escapeHtml(t("risks.mobileColAmount"))}</th>
            <th>${escapeHtml(t("risks.mobileColAnon"))}</th>
          </tr>
        </thead>
        <tbody>
          ${mStats
            .map(
              (m) => `
              <tr>
                <td>${escapeHtml(m.month)}</td>
                <td><strong class="${m.meets_senders_threshold ? "text-danger" : ""}">${m.unique_senders}</strong> / 100</td>
                <td>${m.total_transfers_count}</td>
                <td>${formatKzt(m.total_amount_kzt)}</td>
                <td>${m.anonymous_transfers_count}</td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    `;
  }
}

function renderSimulator(regimes) {
  const currentRegime = state.report?.params?.current_regime;
  el["regime-cards"].innerHTML = (regimes || [])
    .map((sim) => {
      const cardCls = `regime-card ${sim.is_recommended ? "recommended" : ""} ${!sim.is_available ? "unavailable" : ""}`;
      const statusBadge = sim.is_recommended
        ? `<span class="badge badge-ok">${escapeHtml(t("sim.badgeOptimal"))}</span>`
        : !sim.is_available
        ? `<span class="badge badge-critical">${escapeHtml(t("sim.badgeUnavailable"))}</span>`
        : `<span class="badge badge-neutral">+${formatKzt(sim.delta_vs_best_kzt)}</span>`;
      const currentBadge = sim.regime_code === currentRegime
        ? `<span class="badge badge-info">${escapeHtml(t("sim.badgeCurrent"))}</span>`
        : "";

      const ipRef = sim.ip_self_social_reference_kzt > 0
        ? `<div><dt>${escapeHtml(t("sim.ipRefLabel"))}</dt><dd>${formatKzt(sim.ip_self_social_reference_kzt)}</dd></div>`
        : "";

      return `
        <article class="${cardCls}">
          <div class="regime-card-head">
            <h3>${escapeHtml(sim.regime_name)}</h3>
            <div style="display:flex; gap:4px; flex-wrap:wrap; justify-content:flex-end;">
              ${currentBadge}
              ${statusBadge}
            </div>
          </div>
          <div class="regime-total tabular-nums">${formatKzt(sim.total_tax_kzt)}</div>
          <div class="regime-note">${escapeHtml(sim.availability_note)}</div>
          <dl class="mini-dl tabular-nums">
            <div><dt>${escapeHtml(t("sim.effectiveRate"))}</dt><dd>${Number(sim.effective_rate_percent || 0).toFixed(2)}%</dd></div>
            <div><dt>${escapeHtml(t("sim.incomeTaxLabel"))}</dt><dd>${formatKzt(sim.income_tax_kzt)}</dd></div>
            <div><dt>${escapeHtml(t("sim.vatPayableLabel"))}</dt><dd>${formatKzt(sim.vat_payable_kzt)}</dd></div>
            <div><dt>${escapeHtml(t("sim.nonDeductibleLabel"))}</dt><dd>${formatKzt(sim.non_deductible_snr_kzt)}</dd></div>
            ${ipRef}
          </dl>
          <ul class="regime-assumptions">
            ${(sim.assumptions || []).map((a) => `<li>${escapeHtml(a)}</li>`).join("")}
          </ul>
        </article>
      `;
    })
    .join("");

  renderSimulatorSvg(regimes || []);
}

function renderSimulatorSvg(regimes) {
  if (!regimes.length) {
    el["regime-svg-container"].innerHTML = "";
    return;
  }
  const width = 380;
  const height = 225;
  const pad = { top: 24, right: 16, bottom: 48, left: 54 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const rawMaxTax = Math.max(...regimes.map((r) => Number(r.total_tax_kzt || 0)), 1);
  const maxTax = rawMaxTax * 1.15;
  const barW = 58;
  const step = innerW / regimes.length;

  const shortNames = {
    snr: t("sim.shortSnr"),
    our_no_vat: t("sim.shortOurNoVat"),
    our_vat: t("sim.shortOurVat"),
  };

  const bars = regimes.map((r, i) => {
    const cx = pad.left + step * (i + 0.5);
    const x = cx - barW / 2;
    const total = Number(r.total_tax_kzt || 0);
    const incomeTax = Number(r.income_tax_kzt || 0);
    const vatTax = Number(r.vat_payable_kzt || 0);

    const totalH = (total / maxTax) * innerH;
    const incH = (incomeTax / maxTax) * innerH;
    const vatH = Math.max(0, totalH - incH);

    const yBase = pad.top + innerH;
    const yInc = yBase - incH;
    const yVat = yInc - vatH;

    const baseFill = r.is_recommended ? "#059669" : r.is_available ? "#0f4c81" : "#94a3b8";
    const vatFill = r.is_recommended ? "#34d399" : "#d97706";
    const labelText = formatShortKzt(total);
    const tooltip = t("sim.svgTooltip", {
      name: r.regime_name,
      income: formatKzt(incomeTax),
      vat: formatKzt(vatTax),
      total: formatKzt(total),
    });

    return `
      <g>
        <rect x="${x.toFixed(1)}" y="${yInc.toFixed(1)}" width="${barW}" height="${Math.max(1, incH).toFixed(1)}" fill="${baseFill}" rx="3">
          <title>${escapeHtml(tooltip)}</title>
        </rect>
        ${vatH > 0.5 ? `<rect x="${x.toFixed(1)}" y="${yVat.toFixed(1)}" width="${barW}" height="${vatH.toFixed(1)}" fill="${vatFill}" rx="2"></rect>` : ""}
        <text x="${cx.toFixed(1)}" y="${(yBase - totalH - 6).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">${labelText}</text>
        <text x="${cx.toFixed(1)}" y="${height - 24}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">${escapeHtml(shortNames[r.regime_code] || r.regime_code)}</text>
        <text x="${cx.toFixed(1)}" y="${height - 10}" text-anchor="middle" font-size="10" fill="#64748b">${r.is_recommended ? escapeHtml(t("sim.svgBestMark")) : !r.is_available ? escapeHtml(t("sim.svgUnavailableMark")) : ""}</text>
      </g>
    `;
  }).join("");

  el["regime-svg-container"].innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(t("sim.svgAria"))}">
      <line x1="${pad.left}" y1="${pad.top + innerH}" x2="${width - pad.right}" y2="${pad.top + innerH}" stroke="#cbd5e1" stroke-width="1"/>
      <text x="${pad.left - 8}" y="${pad.top + 8}" text-anchor="end" font-size="10" fill="#64748b">${formatShortKzt(maxTax)}</text>
      <text x="${pad.left - 8}" y="${pad.top + innerH}" text-anchor="end" font-size="10" fill="#64748b">0</text>
      ${bars}
    </svg>
  `;
}

function getFilteredTransactions(transactions) {
  const q = state.search.trim().toLowerCase();
  const alertIds = state.alertFilterIds ? new Set(state.alertFilterIds) : null;

  return (transactions || []).filter((tx) => {
    if (alertIds && !alertIds.has(tx.id)) return false;

    if (state.filter === "risk") {
      if (!["b2b_expense_snr", "b2b_expense_unknown", "personal_expense", "mobile_p2p_income"].includes(tx.category)) {
        return false;
      }
    } else if (state.filter === "snr" && tx.category !== "b2b_expense_snr") {
      return false;
    } else if (state.filter === "unknown" && tx.category !== "b2b_expense_unknown") {
      return false;
    } else if (state.filter === "p2p" && tx.category !== "mobile_p2p_income") {
      return false;
    } else if (state.filter === "personal" && tx.category !== "personal_expense") {
      return false;
    } else if (state.filter === "own" && tx.category !== "own_transfer") {
      return false;
    } else if (state.filter === "manual" && !tx.is_manual_override) {
      return false;
    }

    if (q) {
      const hay = `${tx.counterparty_name} ${tx.counterparty_bin_iin || ""} ${tx.purpose} ${tx.reason}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderTransactionsTable(transactions) {
  el["btn-clear-alert-filter"].classList.toggle("hidden", !state.alertFilterIds);

  const filtered = getFilteredTransactions(transactions);
  const totalTx = (transactions || []).length;

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (state.page > totalPages) state.page = totalPages;

  const startIdx = state.showAllRows ? 0 : (state.page - 1) * PAGE_SIZE;
  const slice = state.showAllRows
    ? filtered
    : filtered.slice(startIdx, state.page * PAGE_SIZE);

  if (filtered.length > slice.length) {
    el["tx-visible-count"].textContent = t("table.visibleSlice", {
      from: startIdx + 1,
      to: startIdx + slice.length,
      filtered: filtered.length,
      total: totalTx,
    });
  } else {
    el["tx-visible-count"].textContent = t("table.visibleAll", {
      filtered: filtered.length,
      total: totalTx,
    });
  }

  if (!slice.length) {
    el["tx-tbody"].innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 20px; color: #64748b;">${escapeHtml(t("table.empty"))}</td></tr>`;
  } else {
    const binPrefix = t("holder.binPrefix");
    el["tx-tbody"].innerHTML = slice
      .map((tx) => {
        const isCritical = tx.category === "b2b_expense_snr";
        const isWarning = tx.category === "b2b_expense_unknown" || tx.category === "personal_expense";
        const rowCls = [
          isCritical ? "row-risk-critical" : isWarning ? "row-risk-warning" : "",
          tx.is_manual_override ? "row-manual" : "",
        ]
          .filter(Boolean)
          .join(" ");

        const catOptions = CATEGORY_ORDER.map(
          (val) => `<option value="${val}" ${tx.category === val ? "selected" : ""}>${escapeHtml(getCategoryLabel(val))}</option>`
        ).join("");
        const regOptions = REGIME_ORDER.map(
          (val) => `<option value="${val}" ${tx.counterparty_regime === val ? "selected" : ""}>${escapeHtml(getRegimeLabel(val))}</option>`
        ).join("");

        const amountSign = tx.direction === "income" ? "+" : "−";
        const amountCls = tx.direction === "income" ? "text-ok" : "";

        return `
          <tr class="${rowCls}" data-tx-id="${escapeHtml(tx.id)}">
            <td class="tabular-nums" style="white-space:nowrap">${formatDateRu(tx.date)}</td>
            <td>
              <strong>${escapeHtml(tx.counterparty_name || t("table.unnamed"))}</strong>
              ${tx.counterparty_bin_iin ? `<span class="tx-bin tabular-nums">${escapeHtml(binPrefix)}: ${escapeHtml(tx.counterparty_bin_iin)}</span>` : ""}
            </td>
            <td>
              <div>${escapeHtml(tx.purpose || "—")}</div>
              <span class="tx-reason">${escapeHtml(formatTxReason(tx.reason))}</span>
            </td>
            <td class="num-col tabular-nums ${amountCls}"><strong>${amountSign}${formatKzt(tx.amount, true)}</strong></td>
            <td>
              <select class="tx-select js-tx-category" data-tx-id="${escapeHtml(tx.id)}" aria-label="${escapeHtml(t("table.categoryAria", { id: tx.id }))}">
                ${catOptions}
              </select>
            </td>
            <td>
              <select class="tx-select js-tx-regime" data-tx-id="${escapeHtml(tx.id)}" aria-label="${escapeHtml(t("table.regimeAria", { id: tx.id }))}">
                ${regOptions}
              </select>
            </td>
            <td>
              ${tx.is_manual_override ? `<button type="button" class="btn btn-ghost btn-sm js-tx-reset" data-tx-id="${escapeHtml(tx.id)}" title="${escapeHtml(t("table.resetTxTitle"))}">↺</button>` : ""}
            </td>
          </tr>
        `;
      })
      .join("");
  }

  const showPager = filtered.length > PAGE_SIZE;
  el["tx-pagination"].classList.toggle("hidden", !showPager);
  if (showPager) {
    el["tx-page-info"].textContent = state.showAllRows
      ? t("pagination.allShown", { count: filtered.length })
      : t("pagination.pageInfo", { page: state.page, total: totalPages });
    el["btn-prev-page"].disabled = state.showAllRows || state.page <= 1;
    el["btn-next-page"].disabled = state.showAllRows || state.page >= totalPages;
    el["btn-toggle-all"].textContent = state.showAllRows
      ? t("pagination.perPage", { size: PAGE_SIZE })
      : t("pagination.showAll", { count: filtered.length });
  }
}

function renderPrintTransactions(transactions) {
  const all = transactions || [];
  const priorityRiskCategories = new Set(["b2b_expense_snr", "b2b_expense_unknown", "personal_expense"]);
  const p2pCount = all.filter((tx) => tx.category === "mobile_p2p_income").length;
  const includeP2pRows = p2pCount > 0 && p2pCount <= 10;

  const selected = all.filter(
    (tx) =>
      priorityRiskCategories.has(tx.category) ||
      tx.is_manual_override ||
      (includeP2pRows && tx.category === "mobile_p2p_income")
  );

  const summaryParts = [t("printTx.summaryCount", { count: selected.length })];
  if (!includeP2pRows && p2pCount > 0) {
    summaryParts.push(t("printTx.summaryP2p", { count: p2pCount }));
  }
  el["print-tx-summary"].textContent = summaryParts.join(" · ");

  if (!selected.length) {
    el["print-tx-body"].innerHTML = `<tr><td colspan="5" style="text-align:center; color:#64748b; padding:10px;">${escapeHtml(t("printTx.empty"))}</td></tr>`;
    return;
  }

  const binPrefix = t("holder.binPrefix");
  el["print-tx-body"].innerHTML = selected
    .map((tx) => {
      const amountSign = tx.direction === "income" ? "+" : "−";
      const catLabel = getCategoryLabel(tx.category);
      const regLabel = getRegimeLabel(tx.counterparty_regime);
      const manualMark = tx.is_manual_override ? t("printTx.manualMark") : "";
      return `
        <tr>
          <td class="tabular-nums" style="white-space:nowrap">${formatDateRu(tx.date)}</td>
          <td>
            <strong>${escapeHtml(tx.counterparty_name || t("table.unnamed"))}</strong>
            ${tx.counterparty_bin_iin ? `<div class="tx-bin tabular-nums">${escapeHtml(binPrefix)}: ${escapeHtml(tx.counterparty_bin_iin)}</div>` : ""}
          </td>
          <td>
            <div>${escapeHtml(tx.purpose || "—")}</div>
            <div class="tx-reason">${escapeHtml(formatTxReason(tx.reason))}</div>
          </td>
          <td class="num-col tabular-nums"><strong>${amountSign}${formatKzt(tx.amount, true)}</strong></td>
          <td>${escapeHtml(catLabel)}<div class="tx-bin">${escapeHtml(regLabel)}${escapeHtml(manualMark)}</div></td>
        </tr>
      `;
    })
    .join("");
}

function renderCalendar(events) {
  if (!events || !events.length) {
    el["calendar-list"].innerHTML = `<div class="muted-label">${escapeHtml(t("cal.empty"))}</div>`;
    return;
  }
  el["calendar-list"].innerHTML = events
    .map((ev) => {
      const daysText =
        ev.days_left < 0
          ? t("cal.overdue", { days: Math.abs(ev.days_left) })
          : ev.days_left === 0
          ? t("cal.today")
          : t("cal.daysLeft", { days: ev.days_left });
      const badgeCls = ev.urgency === "urgent" ? "badge-critical" : ev.urgency === "upcoming" ? "badge-warning" : "badge-neutral";
      return `
        <article class="cal-item ${escapeHtml(ev.urgency)}">
          <div class="cal-top">
            <span class="cal-date tabular-nums">${formatDateRu(ev.due_date)}</span>
            <span class="badge ${badgeCls}">${escapeHtml(ev.form_code)} · ${escapeHtml(daysText)}</span>
          </div>
          <div class="cal-title">${escapeHtml(ev.title)}</div>
          <div class="cal-desc">${escapeHtml(ev.description)}</div>
        </article>
      `;
    })
    .join("");
}

function bindEvents() {
  // Переключатель языка интерфейса (Рус | Қаз)
  if (el["lang-switch"]) {
    el["lang-switch"].addEventListener("click", (event) => {
      const btn = event.target.closest("[data-lang]");
      if (btn) setLanguage(btn.dataset.lang);
    });
  }

  // Клик по кнопкам демо
  el["demo-buttons"].addEventListener("click", (event) => {
    const btn = event.target.closest("[data-demo-id]");
    if (btn) runDemo(btn.dataset.demoId);
  });

  // Выбор и перетаскивание файла
  el["btn-pick-file"].addEventListener("click", (e) => {
    e.stopPropagation();
    el["file-input"].click();
  });
  el["drop-zone"].addEventListener("click", () => el["file-input"].click());
  el["drop-zone"].addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el["file-input"].click();
    }
  });
  el["file-input"].addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (file) uploadStatementFile(file);
  });
  el["drop-zone"].addEventListener("dragover", (e) => {
    e.preventDefault();
    el["drop-zone"].classList.add("dragover");
  });
  el["drop-zone"].addEventListener("dragleave", () => el["drop-zone"].classList.remove("dragover"));
  el["drop-zone"].addEventListener("drop", (e) => {
    e.preventDefault();
    el["drop-zone"].classList.remove("dragover");
    const file = e.dataTransfer?.files?.[0];
    if (file) uploadStatementFile(file);
  });

  // Изменение параметров расчёта
  ["param-entity-type", "param-current-regime", "param-vat-mode", "param-include-unknown"].forEach((id) => {
    el[id].addEventListener("change", () => recalculateSession());
  });
  el["param-snr-rate"].addEventListener("input", () => {
    el["param-snr-rate-label"].textContent = `${(Number(el["param-snr-rate"].value) * 100).toFixed(1)}%`;
    clearTimeout(snrRateDebounceTimer);
    snrRateDebounceTimer = setTimeout(() => {
      recalculateSession();
    }, 250);
  });
  el["param-snr-rate"].addEventListener("change", () => {
    clearTimeout(snrRateDebounceTimer);
    recalculateSession();
  });

  // Печать / сохранение отчёта для бухгалтера в PDF
  el["btn-print-report"].addEventListener("click", () => {
    if (!state.report) return;
    renderPrintHeader(state.report);
    window.print();
  });

  // Сброс всех ручных правок
  el["btn-reset-overrides"].addEventListener("click", () => {
    state.tagOverrides = {};
    state.regimeOverrides = {};
    recalculateSession({ tag_overrides: {}, regime_overrides: {} });
  });

  // Фильтр по алерту из блока рисков
  el["risk-alerts-list"].addEventListener("click", (event) => {
    const btn = event.target.closest(".js-filter-alert");
    if (!btn || !state.report) return;
    const alertObj = (state.report.risks.alerts || []).find((a) => a.code === btn.dataset.alertCode);
    if (!alertObj) return;
    state.alertFilterIds = alertObj.transaction_ids || [];
    state.filter = "all";
    state.page = 1;
    el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p.dataset.filter === "all"));
    renderTransactionsTable(state.report.transactions);
    document.querySelector(".table-card").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  el["btn-clear-alert-filter"].addEventListener("click", () => {
    state.alertFilterIds = null;
    state.page = 1;
    if (state.report) renderTransactionsTable(state.report.transactions);
  });

  // Фильтры и поиск таблицы
  el["tx-search"].addEventListener("input", (e) => {
    state.search = e.target.value;
    state.page = 1;
    if (state.report) renderTransactionsTable(state.report.transactions);
  });
  el["tx-filter-pills"].addEventListener("click", (event) => {
    const pill = event.target.closest(".pill");
    if (!pill) return;
    state.filter = pill.dataset.filter || "all";
    state.alertFilterIds = null;
    state.page = 1;
    el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p === pill));
    if (state.report) renderTransactionsTable(state.report.transactions);
  });

  // Пагинация
  el["btn-prev-page"].addEventListener("click", () => {
    if (state.page > 1) {
      state.page -= 1;
      renderTransactionsTable(state.report.transactions);
    }
  });
  el["btn-next-page"].addEventListener("click", () => {
    state.page += 1;
    renderTransactionsTable(state.report.transactions);
  });
  el["btn-toggle-all"].addEventListener("click", () => {
    state.showAllRows = !state.showAllRows;
    state.page = 1;
    renderTransactionsTable(state.report.transactions);
  });

  // Ручное изменение категории или режима контрагента прямо в таблице
  el["tx-tbody"].addEventListener("change", (event) => {
    const target = event.target;
    const txId = target.dataset?.txId;
    if (!txId) return;

    if (target.classList.contains("js-tx-category")) {
      state.tagOverrides[txId] = target.value;
      delete state.regimeOverrides[txId];
      recalculateSession();
    } else if (target.classList.contains("js-tx-regime")) {
      state.regimeOverrides[txId] = target.value;
      delete state.tagOverrides[txId];
      recalculateSession();
    }
  });

  el["tx-tbody"].addEventListener("click", (event) => {
    const resetBtn = event.target.closest(".js-tx-reset");
    if (!resetBtn) return;
    const txId = resetBtn.dataset.txId;
    delete state.tagOverrides[txId];
    delete state.regimeOverrides[txId];
    recalculateSession();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  cacheElements();
  applyStaticTranslations();
  bindEvents();
  loadServerAndDemos();
});
