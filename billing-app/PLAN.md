# Billsafar — Analysis, Reverse Engineering & Build Plan

**Goal:** build our own billing, invoicing, stock and accounts app for small businesses. It should do everything the market leader (Vyapar) does, then do it better.

> **Billsafar** is a working name. Change it before launch, and check that the name and domain are free.
> We copy *features and workflows* only. We never copy Vyapar's name, logo, screens, artwork or text.

---

## 1. What the reference app is

| | |
|---|---|
| App | Vyapar — "Billing & Invoice App" (App Store link given was the UAE store) |
| Who it's for | Small shops, traders, wholesalers, distributors, service businesses |
| Main markets | India (GST), and now the Gulf (UAE / Saudi VAT) |
| Business model | Free to start, then a paid yearly plan (Silver / Gold style tiers) that unlocks more devices, reports and themes |
| Platforms | Android, iPhone, Windows desktop |
| Promise | "Make a professional invoice in seconds, know who owes you, track stock" |

*Note: the App Store page could not be opened from this build environment. This analysis is based on the app's publicly known features. Before launch, install the app and walk through every screen, using the checklist in section 9.*

---

## 2. Feature breakdown (reverse engineering)

What the reference app does, and whether Billsafar v1 does it today.

### 2.1 Sales
| Feature | What it does | Billsafar v1 |
|---|---|---|
| Sale invoice | Bill with items, qty, rate, discount, tax, total, amount received | ✅ |
| Tax invoice format | "TAX INVOICE" title, seller and buyer TRN/GSTIN, tax split by rate | ✅ |
| Cash sale (no customer) | Quick sale to a walk-in customer | ✅ |
| Estimate / quotation | Price offer, can be turned into an invoice | ✅ convert in one tap |
| Sale order | Order before delivery | ✅ |
| Delivery challan / note | Goods sent, not billed yet | ✅ |
| Sale return / credit note | Goods back, reduces what the customer owes, adds stock back | ✅ |
| Payment in (receipt) | Money received, linked to an invoice | ✅ |
| Partial payments, due dates, overdue | Status: Paid / Partial / Unpaid / Overdue | ✅ |
| Round off, other charges | Shipping/packing, rounding | ✅ |
| Amount in words | On printed invoice | ✅ |

### 2.2 Purchases
| Feature | Billsafar v1 |
|---|---|
| Purchase bill (adds stock, records what you owe) | ✅ |
| Purchase order → bill | ✅ |
| Purchase return / debit note | ✅ |
| Payment out (to supplier) | ✅ |

### 2.3 Parties (customers & suppliers)
| Feature | Billsafar v1 |
|---|---|
| Party list with balances ("to receive" / "to pay") | ✅ |
| Opening balance | ✅ |
| Party ledger / statement (print/PDF) | ✅ |
| WhatsApp payment reminder | ✅ |
| Call party | ✅ |
| Party groups, credit limit, shipping address | ⏳ Phase 2 |

### 2.4 Items & inventory
| Feature | Billsafar v1 |
|---|---|
| Products and services, units, sale and purchase price, tax % | ✅ |
| Live stock (purchases add, sales remove, returns reverse) | ✅ |
| Opening stock, low-stock alert | ✅ |
| Manual stock adjustment with reason | ✅ |
| Item code / SKU / HSN, barcode scan with camera | ✅ (scan works where the browser supports it) |
| Item stock history | ✅ |
| Batch / expiry / serial numbers, multiple warehouses | ⏳ Phase 3 |
| Price lists (wholesale vs retail), item images, variants | ⏳ Phase 2 |

### 2.5 Money
| Feature | Billsafar v1 |
|---|---|
| Cash in hand + several bank accounts | ✅ |
| Transfers between accounts, cash adjustments | ✅ |
| Expenses with categories (and input tax) | ✅ |
| Cheque tracking (open / cleared), loans | ⏳ Phase 2 |

### 2.6 Reports
| Report | Billsafar v1 |
|---|---|
| Sales, Purchases, Day book | ✅ |
| Profit & loss | ✅ |
| Tax report (output − input = payable) — VAT or GST | ✅ |
| Party balances, receivables aging | ✅ |
| Stock summary with value | ✅ |
| Item-wise sales & profit | ✅ |
| Expenses by category, cash flow | ✅ |
| Print / PDF and Excel (CSV) export of every report | ✅ |
| Balance sheet, GSTR-1 / GSTR-3B / UAE VAT-201 formats | ⏳ Phase 2–3 |

### 2.7 Printing & sharing
| Feature | Billsafar v1 |
|---|---|
| A4 invoice with logo, bank details, terms, signature | ✅ |
| Thermal 80 mm receipt | ✅ |
| Save as PDF (via print) | ✅ |
| Share by WhatsApp / phone share sheet | ✅ |
| Several invoice themes, own brand colour | ✅ brand colour · ⏳ more themes |
| Bluetooth thermal printer direct | ⏳ native app phase |

### 2.8 Business setup & data
| Feature | Billsafar v1 |
|---|---|
| Business profile, logo, tax number | ✅ |
| Country presets: UAE, Saudi, Oman, Bahrain, India, Pakistan, UK, US | ✅ |
| Custom number prefixes (INV-, BILL-, …) | ✅ |
| Works offline | ✅ |
| Backup / restore file, CSV export | ✅ |
| Dark mode | ✅ |
| Demo data to explore | ✅ |
| Multi-device sync, multiple users with roles | ⏳ Phase 2 (needs a server) |
| Online store / catalogue link | ⏳ Phase 3 |
| E-invoicing (UAE Peppol, India IRN/e-way bill) | ⏳ Phase 3 |

---

## 3. How it works inside (data model)

Everything is built on **one idea: every money event is a "transaction"**. Each transaction type says how it changes three things:

| Type | Party balance | Cash / bank | Stock |
|---|---|---|---|
| Sale invoice | + total − paid now | + paid now | − qty |
| Credit note (sale return) | − total + refunded | − refunded | + qty |
| Payment in | − amount | + amount | — |
| Purchase bill | − total + paid now | − paid now | + qty |
| Debit note (purchase return) | + total − refund | + refund | − qty |
| Payment out | + amount | − amount | — |
| Expense | — | − amount | — |
| Estimate / orders / delivery note | — (no effect until converted) | — | — |

A positive party balance means *they owe you*. A negative one means *you owe them*.

Balances, stock and reports are **always calculated from the transactions**, never stored. So they can never drift out of sync.

```
settings   business profile, country, currency, tax mode (VAT / GST / none), prefixes, invoice look
parties    id, name, type (customer/supplier/both), phone, email, address, taxId, opening
items      id, name, kind (product/service), unit, code, category, sale, purchase, tax, opening, low, adj[]
accounts   id, name, type (cash/bank), opening, adj[] (transfers & adjustments)
txns       id, type, no, date, due, partyId, lines[{itemId,name,qty,rate,disc,tax}],
           charges, roundOff, interstate, sub, tax, byRate, total, paid, account, mode,
           ref (payment → invoice), fromId / convertedTo (estimate → invoice), notes
```

The data model is the most important asset. When we move to a server, we keep it exactly as it is.

---

## 4. Where we beat the reference app

The reference app is powerful but crowded, and many users complain about its paid lock-ins. Our edge:

1. **Simpler.** One "＋ New" button, plain words ("You'll receive", "You'll pay"), no accounting jargon on main screens.
2. **Fair pricing.** Invoices, stock and the main reports are free forever. Charge only for sync, multiple users and advanced compliance.
3. **Gulf-first.** Arabic + English bilingual invoices (Phase 2), AED/SAR by default, VAT-201 ready figures, and UAE e-invoicing when it is required.
4. **Works in the browser too.** No install needed. Open a link on any phone or PC, then install it like an app.
5. **Smart collections.** Aging report, one-tap WhatsApp reminders, and (Phase 2) automatic reminder schedules and payment links (Stripe / Network International / Tap).
6. **AI assistant (Phase 3).** "Make an invoice for Blue Bay Café, 10 coffee beans" by voice or chat; snap a photo of a supplier bill and it becomes a purchase entry; monthly insight ("your margin on olive oil fell 8%").
7. **Privacy.** Data stays on the device unless the user turns on sync.
8. **Better design.** Clean, modern, dark mode, fast on cheap phones.

---

## 5. Roadmap

### Phase 1 — MVP ✅ (this folder, done)
Offline web app that installs on phones and computers: all sales and purchase documents, parties, stock, cash and bank, expenses, 11 reports, A4 and thermal printing, WhatsApp, backup.

### Phase 2 — Sell it (4–6 weeks)
- [ ] Rename and brand: final name, logo, domain, landing page
- [ ] **Accounts & cloud sync** (Supabase or Firebase): login with phone/email, data synced across devices, automatic daily backup
- [ ] **Multiple users with roles** (owner, salesman, accountant)
- [ ] Arabic language + right-to-left layout, bilingual invoice
- [ ] 4–5 invoice themes, item images, price lists (retail / wholesale)
- [ ] Cheques, loans, party groups, credit limits
- [ ] Payment links on invoices (Stripe / Tap / Network International)
- [ ] Scheduled payment reminders (WhatsApp / SMS / email)
- [ ] Balance sheet, UAE VAT-201 summary, India GSTR-1 / 3B export
- [ ] Subscription billing (free / pro) and an in-app upgrade screen

### Phase 3 — Native apps & compliance (6–10 weeks)
- [ ] Wrap as native Android/iOS apps (Capacitor) for the App Store and Play Store
- [ ] Bluetooth thermal printers, barcode scanner on all phones
- [ ] UAE e-invoicing (Peppol, through an accredited service provider) when the law requires it for our users
- [ ] India e-invoice (IRN) and e-way bill
- [ ] Batch / expiry / serial numbers, multiple godowns/warehouses
- [ ] Online store: share a catalogue link, customers place orders that arrive as sale orders
- [ ] AI assistant: voice/chat invoice entry, bill photo → purchase, insights

### Phase 4 — Grow
- [ ] POS mode for counters (big buttons, fast barcode billing, cash drawer)
- [ ] Desktop app (Windows) with keyboard shortcuts
- [ ] Accountant portal: one accountant manages many businesses
- [ ] Integrations: Tally / QuickBooks / Zoho export, bank statement import

---

## 6. Technical plan

| Layer | Now (Phase 1) | Later |
|---|---|---|
| App | One HTML file, plain JavaScript, no build step | Same code split into modules, or moved to React + TypeScript |
| Storage | Browser localStorage on the device | IndexedDB on the device + Postgres on the server (Supabase) with sync |
| Offline | Service worker caches the app | Same, plus a sync queue for changes made offline |
| Install | Web app ("Add to Home Screen") | Capacitor wrapper → App Store and Play Store |
| Hosting | GitHub Pages (free) | Same, or Vercel / Cloudflare Pages |
| Payments | — | Stripe / Tap for subscriptions and invoice payment links |

**Limits of Phase 1 to know about:** data lives in one browser on one device. Clearing browser data erases it, so users must export backups. Phase 2 sync fixes this. localStorage holds about 5 MB, which is roughly 5,000–10,000 invoices. Moving to IndexedDB removes that limit.

---

## 7. Money plan (suggested)

| Plan | Price idea (UAE) | Includes |
|---|---|---|
| Free | AED 0 | 1 device, unlimited invoices, stock, all basic reports, backup file |
| Pro | AED 19–29 / month or AED 199 / year | Cloud sync, 3 devices, payment links, reminders, all themes, Arabic invoices |
| Business | AED 49 / month | Unlimited users with roles, e-invoicing, multiple warehouses, priority support |

---

## 8. Launch checklist (UAE)

- [ ] Final brand name checked against trademarks and app stores
- [ ] Privacy policy and terms (needed for the App Store)
- [ ] Check the invoice format with a UAE accountant (FTA tax-invoice rules: "Tax Invoice" title, supplier TRN, date, number, tax per line or rate, totals in AED)
- [ ] Arabic translation reviewed by a native speaker
- [ ] 10 test shops use it for 2 weeks; fix what confuses them
- [ ] Short demo videos (TikTok / Instagram / YouTube Shorts): "Make an invoice in 10 seconds", "See who owes you money"
- [ ] App Store / Play Store listing with screenshots

---

## 9. How to finish the reverse engineering (do this on your phone)

Install the reference app and note, for each item below, how many taps it takes and anything we do not have yet:

1. First open and sign-up steps
2. Make a sale invoice with 3 items, one discount, part payment
3. Share it on WhatsApp and print it — what does the PDF look like?
4. Receive the rest of the payment
5. Make a quotation and convert it
6. Add a purchase and check stock went up
7. Open every report in the Reports menu (list their names)
8. Open Settings and list every option
9. Note every place it asks you to pay / upgrade
10. Take screenshots of anything you like or dislike, and share them here — we will add the gaps to Phase 2.

---

## 10. Files

| File | What it is |
|---|---|
| `index.html` | The whole app |
| `manifest.webmanifest`, `sw.js`, `icon*.png`, `icon.svg` | Install as an app and work offline |
| `PLAN.md` | This document |

---

## Global edition (built)

Goal: one app for every country, not one per country.

- **Countries:** ~244 countries and territories. Picking one sets its currency and its tax preset: name, rate and tax-ID label. Examples: UAE VAT 5% TRN, Saudi Arabia VAT 15%, India GST 18% (CGST+SGST/IGST), Pakistan Sales Tax 18%, Germany USt 19%, Japan 消費税 10%. "Other" means no tax. Every preset can be edited.
- **Currencies:** every ISO currency the browser knows (~160+), with local names and the correct decimals (JPY has 0, KWD/BHD/OMR have 3).
- **Languages (12 + English):** Arabic, Urdu, Hindi, Bengali, French, Spanish, Portuguese, German, Turkish, Indonesian, Russian, Chinese. Arabic and Urdu use a full right-to-left layout. On first start the app picks the phone's language.
- **Invoice language:** separate from the app language. Optional **bilingual invoices** (e.g. "Total / الإجمالي"), as needed for UAE/KSA tax invoices.
- Numbers and dates are formatted for the chosen country. Country and currency names appear in the user's language.
- Translations live in `i18n/*.txt` (one phrase per line, aligned to `keys.txt`). Run `python3 i18n/build.py` to embed them.

### Next for global
1. More languages: Farsi, Swahili, Tagalog, Thai, Vietnamese, Malay, Italian, Japanese, Korean, Tamil, Marathi, Nepali, Polish, Dutch.
2. Foreign-currency invoices per transaction, with an exchange rate and a realized FX gain/loss.
3. Country e-invoicing: KSA ZATCA QR (phase 1), India e-way bill/e-invoice IRN, EU Peppol, Mexico CFDI, and others.
4. Have local accountants verify the tax presets. Rates change, so ship them as remote config.
5. Professional review of the translations, plus a "suggest better translation" button.
