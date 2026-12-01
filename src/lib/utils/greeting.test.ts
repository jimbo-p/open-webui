import { describe, expect, it } from 'vitest';
import { firstNameOf, getGreeting } from './greeting';

describe('first name used in the new-chat greeting', () => {
	it('uses the first word of a "First Last" name', () => {
		expect(firstNameOf('Andrew Pruet')).toBe('Andrew');
		expect(firstNameOf('  tim  ')).toBe('Tim');
	});

	it('uses the word after the comma of a "Last, First" directory name', () => {
		expect(firstNameOf('Pruet, Andrew')).toBe('Andrew');
		expect(firstNameOf('Pruet,Andrew')).toBe('Andrew');
		expect(firstNameOf('Garcia Lopez, maria elena')).toBe('Maria');
		expect(firstNameOf('Smith, John, PE')).toBe('John');
	});

	it('falls back to the word before a comma that nothing follows', () => {
		expect(firstNameOf('Pruet,')).toBe('Pruet');
		expect(firstNameOf('Pruet, ')).toBe('Pruet');
	});

	it('returns nothing for a missing name, so no greeting is shown', () => {
		expect(firstNameOf(undefined)).toBe('');
		expect(firstNameOf(null)).toBe('');
		expect(firstNameOf('   ')).toBe('');
		expect(firstNameOf(',')).toBe('');
	});

	it('greets a "Last, First" name without a stray comma', () => {
		const t = (_key: string, { name }: { name: string }) => `Good day, ${name}.`;
		expect(getGreeting(t, firstNameOf('Pruet, Andrew'))).toBe('Good day, Andrew.');
	});
});
