import flet as ft

def main(page: ft.Page):
    print('quick_flet_test: main called; route =', page.route)
    page.add(ft.Text('Flet OK'))

if __name__ == '__main__':
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8552)