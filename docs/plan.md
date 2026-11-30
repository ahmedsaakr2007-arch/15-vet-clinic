# Plan (PawsCare, vet clinic and pet adoption)

## Users
| User | What they do |
| --- | --- |
| Pet parent | Manages pets, books visits, asks refills, boards pets, adopts, pays invoices |
| Vet / reception | Calendar, visit notes, vaccines, prescriptions, pharmacy, labs, boarding, billing |
| Admin | Shelter pipeline, fosters, reports, people, services, activity |

## Look
Layout and colours follow real systems. Owner face: Chewy blue #1C49C2 with Rover green accents and Petfinder purple #6504B5 for adoption (pet cards, match score, favourites). Clinic face: Vetspire teal #036A93 / #0482B4 on a Bunker #101820 rail, with an ezyVet style calendar (one column per vet or room, appointment type colours, double-click to book). Shelter and admin face: Petfinder purple #6504B5 on a gravel #3A353E rail. Dark mode lifts every accent and keeps light text on dark surfaces.

## Rules (R1-R20)
- R1  an appointment must sit inside clinic hours (Mon-Sat 08:00-18:00) and cannot overlap another one on the same vet or room
- R2  an appointment starts in the future on a 15-minute grid and lasts as long as its type
- R3  one pet cannot be booked twice at the same time
- R4  status flow: booked > checked_in > in_progress > completed; a cancel under 4 hours before start is a late cancel; no_show only after the start time
- R5  a vaccine must fit the species; the next due date is given date + the vaccine interval; the same vaccine cannot be given twice within 14 days
- R6  vaccine status: current, due soon (30 days) or overdue
- R7  a dose is mg per kg of the latest weight; the amount is checked against the medication dose range (+-25%)
- R8  a refill needs an active prescription with refills left, not controlled, and at least 80% of the days used
- R9  stock never goes below 0; a controlled medication can only be given by a vet; low stock flag at the reorder level
- R10 a medication whose name matches a pet allergy is blocked
- R11 a SOAP note can be signed only with all four parts and a weight; a signed note is locked
- R12 an invoice is lines + 14% tax; a paid invoice is locked; only an admin voids
- R13 an invoice is paid in full with one method
- R14 a lab value outside the reference range is flagged low or high
- R15 one active application per pet and person, at most 3 active per person, only for an available pet
- R16 approving an application puts the pet on pending and puts other applications on hold
- R17 the adoption fee depends on age (puppy or kitten +25%, senior -30%) and neutered status
- R18 compatibility warnings: kids, dogs, cats, yard, energy; each adds to the review notes
- R19 a person fosters at most 2 pets; only a shelter pet that is not adopted can be fostered
- R20 boarding needs current core vaccines, a free kennel of the right size, and the checkout creates an invoice (nights x rate)
