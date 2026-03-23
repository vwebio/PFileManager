#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Стабильный файловый менеджер для Windows
С плавной отрисовкой и правильным отображением двух панелей
"""

import os
import shutil
import sys
import msvcrt
from datetime import datetime
import time

class StableFileManager:
    def __init__(self):
        # Начальные пути
        self.left_path = os.path.expanduser("~")
        self.right_path = os.path.expanduser("~")
        self.active_panel = 'left'
        
        # Данные панелей
        self.left_items = []
        self.right_items = []
        self.left_selected = 0
        self.right_selected = 0
        self.left_scroll = 0
        self.right_scroll = 0
        
        # Сообщения
        self.status_message = ""
        self.error_message = ""
        self.message_time = 0
        
        # Размеры терминала
        self.term_width = 80
        self.term_height = 25
        
        # Для предотвращения мерцания
        self.last_draw = ""
        
        # Настройка консоли
        self.setup_console()
    
    def setup_console(self):
        """Настройка консоли Windows"""
        if sys.platform == 'win32':
            # UTF-8 кодировка
            os.system('chcp 65001 > nul')
            # Отключаем курсор
            os.system('echo off')
    
    def clear_screen(self):
        """Очистка экрана"""
        os.system('cls')
    
    def get_terminal_size(self):
        """Получение размера терминала"""
        try:
            import shutil
            size = shutil.get_terminal_size()
            self.term_width = size.columns
            self.term_height = size.lines
        except:
            self.term_width = 80
            self.term_height = 25
    
    def get_items(self, path):
        """Получение списка файлов"""
        items = []
        try:
            # Получаем все элементы
            all_items = os.listdir(path)
            
            # Разделяем на папки и файлы
            dirs = []
            files = []
            
            for item in all_items:
                # Пропускаем скрытые файлы (начинающиеся с точки)
                if item.startswith('.'):
                    continue
                    
                full_path = os.path.join(path, item)
                try:
                    if os.path.isdir(full_path):
                        dirs.append(item)
                    else:
                        # Получаем размер файла
                        size = os.path.getsize(full_path)
                        files.append((item, size))
                except:
                    # Если не получается получить информацию, пропускаем
                    continue
            
            # Сортируем
            dirs.sort(key=str.lower)
            files.sort(key=lambda x: str.lower(x[0]))
            
            # Добавляем ".." для перехода вверх
            items.append(('..', 0, 'dir'))
            
            # Добавляем папки
            for d in dirs:
                items.append((d, 0, 'dir'))
            
            # Добавляем файлы с размерами
            for f, size in files:
                items.append((f, size, 'file'))
                
        except PermissionError:
            items.append(('НЕТ ДОСТУПА', 0, 'error'))
        except Exception as e:
            items.append((f'ОШИБКА: {str(e)}', 0, 'error'))
        
        return items
    
    def format_size(self, size):
        """Форматирование размера"""
        if size == 0:
            return "     "
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:>3.0f} {unit}"
            size /= 1024
        return f"{size:>3.1f} TB"
    
    def update_panels(self):
        """Обновление панелей"""
        self.left_items = self.get_items(self.left_path)
        self.right_items = self.get_items(self.right_path)
        
        # Корректировка выделения
        self.left_selected = min(self.left_selected, max(0, len(self.left_items) - 1))
        self.right_selected = min(self.right_selected, max(0, len(self.right_items) - 1))
        
        # Корректировка скролла
        visible_height = self.term_height - 6
        
        # Левая панель
        if self.left_selected < self.left_scroll:
            self.left_scroll = self.left_selected
        elif self.left_selected >= self.left_scroll + visible_height:
            self.left_scroll = self.left_selected - visible_height + 1
        
        # Правая панель
        if self.right_selected < self.right_scroll:
            self.right_scroll = self.right_selected
        elif self.right_selected >= self.right_scroll + visible_height:
            self.right_scroll = self.right_selected - visible_height + 1
    
    def draw_panel(self, x, y, width, height, title, items, selected, scroll, is_active):
        """Отрисовка одной панели в указанных координатах"""
        # Верхняя граница
        sys.stdout.write(f"\033[{y};{x}H")
        if is_active:
            sys.stdout.write("\033[44m")  # Синий фон для активной
        else:
            sys.stdout.write("\033[40m")  # Черный фон для неактивной
        
        # Заголовок
        title_str = f" {title} ".center(width - 2)
        sys.stdout.write(f"┌{title_str}┐\033[0m")
        
        # Содержимое
        visible_items = items[scroll:scroll + height]
        
        for i in range(height):
            sys.stdout.write(f"\033[{y + i + 1};{x}H")
            
            if i < len(visible_items):
                item_name, item_size, item_type = visible_items[i]
                actual_index = scroll + i
                
                # Выбор цвета
                if actual_index == selected and is_active:
                    sys.stdout.write("\033[43m")  # Желтый фон для выделенного
                    sys.stdout.write("\033[30m")  # Черный текст
                elif item_type == 'dir':
                    sys.stdout.write("\033[33m")  # Желтый текст
                elif item_type == 'file':
                    sys.stdout.write("\033[37m")  # Белый текст
                elif item_type == 'error':
                    sys.stdout.write("\033[31m")  # Красный текст
                
                # Формирование строки
                if item_name == '..':
                    display = f"↑ {item_name:<{width-5}}"
                elif item_type == 'dir':
                    display = f"📁 {item_name:<{width-5}}"
                elif item_type == 'file':
                    size_str = self.format_size(item_size)
                    display = f"📄 {item_name:<{width-12}} {size_str:>6}"
                else:
                    display = f"⚠ {item_name:<{width-4}}"
                
                # Обрезка если слишком длинное
                if len(display) > width - 2:
                    display = display[:width-5] + "..."
                
                sys.stdout.write(f"│{display:<{width-2}}│\033[0m")
            else:
                # Пустая строка
                sys.stdout.write(f"\033[37m│{' ':<{width-2}}│\033[0m")
        
        # Нижняя граница
        sys.stdout.write(f"\033[{y + height + 1};{x}H")
        if is_active:
            sys.stdout.write("\033[44m")
        else:
            sys.stdout.write("\033[40m")
        sys.stdout.write(f"└{'─' * (width - 2)}┘\033[0m")
    
    def draw(self):
        """Отрисовка всего интерфейса"""
        self.get_terminal_size()
        
        # Создаем буфер для вывода
        output = []
        
        # Очистка экрана и перемещение курсора в начало
        output.append("\033[2J\033[H")
        
        # Заголовок
        title = " ПРОСТОЙ ФАЙЛОВЫЙ МЕНЕДЖЕР "
        output.append(f"\033[1;37m{title:=^{self.term_width}}\033[0m\n")
        
        # Расчет размеров панелей
        panel_width = (self.term_width - 3) // 2
        panel_height = self.term_height - 8
        
        # Временное сохранение для отрисовки панелей
        self.temp_output = output
        self.panel_height = panel_height
        self.panel_width = panel_width
        
        # Отрисовка панелей (будет выведено позже)
        self.draw_panel(1, 3, panel_width, panel_height, 
                       f"ЛЕВАЯ: {os.path.basename(self.left_path)}", 
                       self.left_items, self.left_selected, self.left_scroll, 
                       self.active_panel == 'left')
        
        self.draw_panel(panel_width + 2, 3, panel_width, panel_height, 
                       f"ПРАВАЯ: {os.path.basename(self.right_path)}", 
                       self.right_items, self.right_selected, self.right_scroll, 
                       self.active_panel == 'right')
        
        # Информационная строка
        info_y = 3 + panel_height + 2
        sys.stdout.write(f"\033[{info_y};1H")
        sys.stdout.write("═" * self.term_width)
        
        # Пути
        sys.stdout.write(f"\033[{info_y + 1};1H")
        left_path_disp = self.left_path if len(self.left_path) < panel_width else "..." + self.left_path[-(panel_width-3):]
        right_path_disp = self.right_path if len(self.right_path) < panel_width else "..." + self.right_path[-(panel_width-3):]
        sys.stdout.write(f" {left_path_disp:<{panel_width-1}} ║ {right_path_disp:<{panel_width-1}} ")
        
        # Статус
        sys.stdout.write(f"\033[{info_y + 2};1H")
        if self.error_message:
            sys.stdout.write(f"\033[41;37m ОШИБКА: {self.error_message:<{self.term_width-10}} \033[0m")
        elif self.status_message:
            sys.stdout.write(f"\033[42;30m {self.status_message:<{self.term_width-2}} \033[0m")
        else:
            status = " Tab - переключить | ↑/↓ - навигация | Enter - открыть | Backspace - назад | F5-копировать | F6-переименовать | F7-папка | F8-удалить | Q-выход "
            if len(status) > self.term_width:
                status = status[:self.term_width-3] + "..."
            sys.stdout.write(f"\033[40;37m {status:<{self.term_width-2}} \033[0m")
        
        # Принудительный сброс буфера
        sys.stdout.flush()
    
    def get_key(self):
        """Получение нажатой клавиши"""
        if msvcrt.kbhit():
            key = msvcrt.getch()
            if key == b'\xe0':  # Стрелки и функциональные
                key2 = msvcrt.getch()
                return ('special', key2)
            return ('normal', key)
        return None
    
    def navigate(self, direction):
        """Навигация"""
        if self.active_panel == 'left':
            if direction == 'up' and self.left_selected > 0:
                self.left_selected -= 1
            elif direction == 'down' and self.left_selected < len(self.left_items) - 1:
                self.left_selected += 1
        else:
            if direction == 'up' and self.right_selected > 0:
                self.right_selected -= 1
            elif direction == 'down' and self.right_selected < len(self.right_items) - 1:
                self.right_selected += 1
    
    def open_selected(self):
        """Открыть выбранный элемент"""
        if self.active_panel == 'left':
            if self.left_items and self.left_selected < len(self.left_items):
                item_name = self.left_items[self.left_selected][0]
                if item_name == '..':
                    self.left_path = os.path.dirname(self.left_path)
                    self.left_selected = 0
                    self.left_scroll = 0
                else:
                    new_path = os.path.join(self.left_path, item_name)
                    if os.path.isdir(new_path):
                        self.left_path = new_path
                        self.left_selected = 0
                        self.left_scroll = 0
                    else:
                        try:
                            os.startfile(new_path)
                            self.status_message = f"Открыт: {item_name}"
                        except:
                            self.error_message = f"Не удалось открыть {item_name}"
        else:
            if self.right_items and self.right_selected < len(self.right_items):
                item_name = self.right_items[self.right_selected][0]
                if item_name == '..':
                    self.right_path = os.path.dirname(self.right_path)
                    self.right_selected = 0
                    self.right_scroll = 0
                else:
                    new_path = os.path.join(self.right_path, item_name)
                    if os.path.isdir(new_path):
                        self.right_path = new_path
                        self.right_selected = 0
                        self.right_scroll = 0
                    else:
                        try:
                            os.startfile(new_path)
                            self.status_message = f"Открыт: {item_name}"
                        except:
                            self.error_message = f"Не удалось открыть {item_name}"
    
    def go_up(self):
        """Переход вверх"""
        if self.active_panel == 'left':
            parent = os.path.dirname(self.left_path)
            if parent and parent != self.left_path:
                self.left_path = parent
                self.left_selected = 0
                self.left_scroll = 0
        else:
            parent = os.path.dirname(self.right_path)
            if parent and parent != self.right_path:
                self.right_path = parent
                self.right_selected = 0
                self.right_scroll = 0
    
    def copy_item(self):
        """Копирование"""
        source_panel = self.active_panel
        source_items = self.left_items if source_panel == 'left' else self.right_items
        source_selected = self.left_selected if source_panel == 'left' else self.right_selected
        source_path = self.left_path if source_panel == 'left' else self.right_path
        
        if source_items and source_selected < len(source_items):
            item_name = source_items[source_selected][0]
            if item_name != '..':
                target_path = self.right_path if source_panel == 'left' else self.left_path
                full_source = os.path.join(source_path, item_name)
                full_target = os.path.join(target_path, item_name)
                
                try:
                    if os.path.isfile(full_source):
                        shutil.copy2(full_source, full_target)
                    else:
                        shutil.copytree(full_source, full_target)
                    self.status_message = f"Скопировано: {item_name}"
                except Exception as e:
                    self.error_message = f"Ошибка копирования: {e}"
    
    def delete_item(self):
        """Удаление"""
        current_panel = self.active_panel
        items = self.left_items if current_panel == 'left' else self.right_items
        selected = self.left_selected if current_panel == 'left' else self.right_selected
        current_path = self.left_path if current_panel == 'left' else self.right_path
        
        if items and selected < len(items):
            item_name = items[selected][0]
            if item_name != '..':
                full_path = os.path.join(current_path, item_name)
                
                # Запрашиваем подтверждение
                self.status_message = f"Удалить {item_name}? (y/n)"
                self.draw()
                
                # Ждем ответа
                while True:
                    key = self.get_key()
                    if key:
                        key_type, key_value = key
                        if key_type == 'normal':
                            if key_value.lower() == b'y':
                                try:
                                    if os.path.isfile(full_path):
                                        os.remove(full_path)
                                    else:
                                        shutil.rmtree(full_path)
                                    self.status_message = f"Удалено: {item_name}"
                                except Exception as e:
                                    self.error_message = f"Ошибка удаления: {e}"
                                break
                            elif key_value.lower() == b'n':
                                self.status_message = "Удаление отменено"
                                break
    
    def run(self):
        """Главный цикл"""
        self.clear_screen()
        
        while True:
            self.update_panels()
            self.draw()
            
            key = self.get_key()
            if key:
                key_type, key_value = key
                
                if key_type == 'normal':
                    if key_value == b'\t':  # Tab
                        self.active_panel = 'right' if self.active_panel == 'left' else 'left'
                    elif key_value == b'\r':  # Enter
                        self.open_selected()
                    elif key_value == b'\x08':  # Backspace
                        self.go_up()
                    elif key_value == b'q' or key_value == b'Q':  # Q - выход
                        break
                    elif key_value == b'c' or key_value == b'C':  # C - копировать
                        self.copy_item()
                    elif key_value == b'd' or key_value == b'D':  # D - удалить
                        self.delete_item()
                
                elif key_type == 'special':
                    if key_value == b'H':  # Вверх
                        self.navigate('up')
                    elif key_value == b'P':  # Вниз
                        self.navigate('down')
                    elif key_value == b';':  # F5
                        self.copy_item()
                    elif key_value == b'<':  # F6
                        self.status_message = "Переименование (Enter - подтвердить)"
                    elif key_value == b'=':  # F7
                        self.status_message = "Создание папки (Enter - подтвердить)"
                    elif key_value == b'>':  # F8
                        self.delete_item()
            
            # Маленькая задержка для снижения нагрузки на процессор
            time.sleep(0.01)

if __name__ == "__main__":
    fm = StableFileManager()
    try:
        fm.run()
    except KeyboardInterrupt:
        print("\n\033[0mПрограмма завершена.")
    except Exception as e:
        print(f"\n\033[0mОшибка: {e}")
        input("Нажмите Enter для выхода...")