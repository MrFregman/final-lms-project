/* Higher / Lower - игровая логика на клиенте.
 *
 * Механика: обе карточки кликабельны. Игрок просто кликает на того,
 * у кого, по его мнению, больше показатель. Сервер сам решает,
 * правильный выбор или нет.
 *
 * Управление:
 *   - Клик/Enter/Space по любой карточке = выбор этого персонажа
 *   - Клавиатура: ← или A = выбрать левого, → или D = выбрать правого
 */

(function () {
    'use strict';

    const playScreen = document.querySelector('.play-screen');
    if (!playScreen) return;

    const mode = playScreen.dataset.mode;
    const scoreEl = document.getElementById('score');
    const firstCard = document.getElementById('firstCard');
    const secondCard = document.getElementById('secondCard');
    const revealedValue = document.getElementById('revealedValue');
    const secondStatBlock = document.getElementById('secondStat');
    const finalScoreEl = document.getElementById('finalScore');
    const goMessageEl = document.getElementById('goMessage');
    const gameOverModal = new bootstrap.Modal(
        document.getElementById('gameOverModal')
    );

    let isProcessing = false;

    /**
     * Возвращает мотивирующее сообщение по итогу игры.
     */
    function getEndMessage(score) {
        if (score === 0) return 'Ноль очков! Попробуй ещё раз.';
        if (score < 3) return 'Только разогрелся.';
        if (score < 7) return 'Неплохо! Можешь и лучше.';
        if (score < 12) return 'Отличный результат!';
        if (score < 20) return 'Эксперт! Ты явно следишь за знаменитостями.';
        return 'Невероятно! Ты король Higher Lower.';
    }

    /**
     * Заменяет содержимое второй (закрытой) карточки на нового персонажа.
     */
    function loadNextCelebrity(celeb) {
        const inner = secondCard.querySelector('.celeb-card-inner');
        const eyebrow = secondCard.querySelector('.celeb-eyebrow');
        const name = secondCard.querySelector('.celeb-name');

        inner.style.opacity = '0';
        setTimeout(() => {
            inner.style.backgroundImage =
                `url('/static/uploads/${celeb.image}'), url('/static/img/default_celeb.svg')`;
            const eyebrowText = [celeb.profession, celeb.country]
                .filter(Boolean).join(' · ');
            eyebrow.textContent = eyebrowText || '—';
            name.textContent = celeb.name;
            secondCard.dataset.celebId = celeb.id;
            inner.style.opacity = '1';

            // Возвращаем интерфейс: знак вопроса вместо значения
            revealedValue.classList.remove('show');
            revealedValue.textContent = '';
            const questionMark = secondStatBlock.querySelector('.stat-question');
            if (questionMark) questionMark.style.display = '';

            // Снова активируем обе карточки
            firstCard.classList.add('is-clickable');
            secondCard.classList.add('is-clickable');
            firstCard.classList.remove('picked-correct', 'picked-wrong', 'not-picked');
            secondCard.classList.remove('picked-correct', 'picked-wrong', 'not-picked');
            isProcessing = false;
        }, 280);
    }

    /**
     * Swap: вторая карточка визуально становится первой.
     */
    function swapCards() {
        firstCard.style.transition = 'opacity .25s ease';
        firstCard.style.opacity = '0';
        setTimeout(() => {
            const newInner = secondCard.querySelector('.celeb-card-inner').cloneNode(true);

            // Превращаем "?" в открытое значение (то, что только что показали)
            const statBlock = newInner.querySelector('.celeb-stat-unknown');
            if (statBlock) {
                const valueText = revealedValue.textContent;
                const prefix = statBlock.querySelector('.stat-prefix').textContent.trim();
                statBlock.innerHTML = `
                    <span class="stat-prefix">${prefix}</span>
                    <span class="stat-value">${valueText}</span>
                `;
                statBlock.classList.remove('celeb-stat-unknown');
            }
            firstCard.querySelector('.celeb-card-inner').replaceWith(newInner);
            firstCard.dataset.celebId = secondCard.dataset.celebId;
            firstCard.style.opacity = '1';
        }, 250);
    }

    /**
     * Показывает раскрытое значение второй карточки (визуальная реакция).
     */
    function revealSecondValue(formatted) {
        const questionMark = secondStatBlock.querySelector('.stat-question');
        if (questionMark) questionMark.style.display = 'none';
        revealedValue.textContent = formatted;
        revealedValue.classList.add('show');
    }

    /**
     * Отправляет выбор на сервер и обрабатывает ответ.
     * @param {number} pickedId - id выбранной знаменитости
     * @param {HTMLElement} pickedCard - DOM-узел выбранной карточки
     * @param {HTMLElement} otherCard - DOM-узел невыбранной карточки
     */
    async function handlePick(pickedId, pickedCard, otherCard) {
        if (isProcessing) return;
        isProcessing = true;

        // Блокируем дальнейшие клики
        firstCard.classList.remove('is-clickable');
        secondCard.classList.remove('is-clickable');

        try {
            const response = await fetch(`/play/${mode}/guess`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ picked_id: pickedId }),
            });
            const data = await response.json();

            if (data.error) {
                console.error(data.error);
                isProcessing = false;
                firstCard.classList.add('is-clickable');
                secondCard.classList.add('is-clickable');
                return;
            }

            // Открываем значение второй карточки (если оно было закрыто)
            // - значение всегда показываем, чтобы игрок видел расклад
            revealSecondValue(data.second_formatted);

            // Помечаем карточки визуально
            otherCard.classList.add('not-picked');
            if (data.correct) {
                pickedCard.classList.add('picked-correct');
            } else {
                pickedCard.classList.add('picked-wrong');
                // Если игрок ошибся - подсвечиваем правильный ответ
                const correctId = data.first_value > data.second_value
                    ? data.first_id
                    : data.second_id;
                if (correctId === parseInt(otherCard.dataset.celebId, 10)) {
                    otherCard.classList.remove('not-picked');
                    otherCard.classList.add('picked-correct');
                }
            }

            scoreEl.textContent = data.score;

            if (data.game_over) {
                setTimeout(() => {
                    finalScoreEl.textContent = data.score;
                    goMessageEl.textContent = getEndMessage(data.score);
                    gameOverModal.show();
                }, 1800);
            } else if (data.correct && data.next) {
                setTimeout(() => {
                    swapCards();
                    setTimeout(() => loadNextCelebrity(data.next), 320);
                }, 1800);
            }
        } catch (err) {
            console.error('Ошибка при отправке выбора:', err);
            isProcessing = false;
            firstCard.classList.add('is-clickable');
            secondCard.classList.add('is-clickable');
        }
    }

    /**
     * Обработчик клика по карточке.
     */
    function onCardClick(card) {
        if (isProcessing || !card.classList.contains('is-clickable')) return;
        const pickedId = parseInt(card.dataset.celebId, 10);
        const otherCard = card === firstCard ? secondCard : firstCard;
        handlePick(pickedId, card, otherCard);
    }

    // === Подписки на клики и клавиатуру ===
    [firstCard, secondCard].forEach(card => {
        card.addEventListener('click', () => onCardClick(card));
        card.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                onCardClick(card);
            }
        });
    });

    // Горячие клавиши: ← / A = левая, → / D = правая
    document.addEventListener('keydown', (e) => {
        if (isProcessing) return;
        const tag = (e.target.tagName || '').toLowerCase();
        if (tag === 'input' || tag === 'textarea') return;

        if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') {
            e.preventDefault();
            onCardClick(firstCard);
        }
        if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') {
            e.preventDefault();
            onCardClick(secondCard);
        }
    });
})();
